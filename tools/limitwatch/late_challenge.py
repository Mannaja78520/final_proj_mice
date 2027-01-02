"""A task that missed its own finish time is challenged once by another AI (user 2026-12-27).

`handoff.py eta` makes the owner write what is left, why, and one tight time. AI Watch looks at that time here.
When it passes and the work is not done, another AI reads those three and says where the work is stuck and whether
the method must change. One challenge for each missed time, one at a time, read only.
Everything is kept in .local/ai_watch/challenges/<task>.json and never in the task file, which the owner is writing.
`handoff.py check | renew | eta | board` show the answer.
"""
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import handoff_lease as L

sys.path.append(str(Path(__file__).resolve().parents[2] / "main_python"))
import ai_status  # noqa: E402

UTC = dt.timezone.utc
MAX_AGE = dt.timedelta(hours=24)        # an older miss belongs to a forgotten file
TIMEOUT = dt.timedelta(minutes=20)
MAX_TRIES = 2
MAX_ANSWER = 3000


def record_path(root, name):
    return Path(root) / ".local" / "ai_watch" / "challenges" / (name + ".json")


def load(path):
    try:
        rec = json.loads(Path(path).read_text(encoding="utf-8"))
        return rec if isinstance(rec, dict) else {}
    except (OSError, ValueError):
        return {}


def save(path, rec):
    """Whole file or nothing: `handoff.py` may read it at any moment."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def handle(name):
    """Process and log name of a challenge. No task can have it: a task name is a file name without a slash."""
    return "@late/" + name


def missed_times(late):
    """The ETA texts that `Late:` says were missed, oldest first."""
    return re.findall(r"(?:^| / )missed (.+?): ", late or "")


def answer_for(root, name, eta, late="", now=None):
    """The answer about the current time, or about the one missed just before it while the current one still runs."""
    answer = load(record_path(root, name)).get("answer") or {}
    due = ai_status.eta_end(eta)
    over = bool(due) and (now or dt.datetime.now(UTC)).timestamp() > due      # this time has its own challenge now
    return answer if answer.get("eta") and answer["eta"] in [eta] + ([] if over else missed_times(late)[-1:]) else None


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _times(task):
    return {"eta": task.f.get("ETA", "").strip(), "left": task.f.get("Left", "").strip(),
            "why": task.f.get("ETA-why", "").strip()}


class LateChallenge:
    def __init__(self, dispatcher):
        self.d = dispatcher
        self.procs = dispatcher.completion.procs
        self.dir = record_path(dispatcher.repo_root, "x").parent

    # ---- what runs ---------------------------------------------------------------------
    def _records(self):
        return [(p.stem, load(p)) for p in sorted(self.dir.glob("*.json"))] if self.dir.is_dir() else []

    def running_on(self, agent):
        """Names of the challenges this AI answers now; has_capacity() counts them."""
        return [name for name, rec in self._records()
                if (rec.get("run") or {}).get("agent") == agent
                and self.procs.alive(rec["run"], self.d._procs.get(handle(name)))]

    def outstanding(self):
        """True while a challenge is not ended yet; AI Watch must not stop itself before that."""
        return any(rec.get("run") for _, rec in self._records())

    def _save(self, name, rec):
        save(record_path(self.d.repo_root, name), rec)

    # ---- which task --------------------------------------------------------------------
    @staticmethod
    def _passed(eta, now):
        """True when this time passed, but not longer ago than a day."""
        due = ai_status.eta_end(eta)
        return bool(due) and 0 < now.timestamp() - due <= MAX_AGE.total_seconds()

    def _active(self, name, task, copy, now):
        """Somebody works on it now and waits for nothing."""
        branch = task.branch or copy.get("branch")      # the newest copy can lie in a checkout of another branch
        if (copy.get("unsure") or not copy.get("worktree")      # its files are on another PC, whose AI Watch asks
                or task.status in ("done", "blocked") or task.f.get("Waiting-for", "").strip()
                or task.f.get("Queue", "").strip().lower() == "paused" or self.d.is_done(task, copy)
                or self.d.waits_for_person(branch)):
            return False
        pr = self.d._open_prs.get(branch)
        if pr and not self.d.pr_needs_repair(pr):
            return False                        # a ready pull request waits for CI and the merge, not for the owner
        job = self.d.state["auto_jobs"].get(name) or {}
        if job.get("waiting") or job.get("awaiting_merge"):
            return False
        if self.d._can_reassign_live(task, self.d.registry.resolve(task.owner), now):
            return False                        # its AI is out of quota: the work stands still for that reason
        return task.live(now) or bool(job and self.procs.alive(job, self.d._procs.get(name)))

    def _note(self, name, task, now):
        """Remember the current time, and queue the missed one unless it already had its challenge."""
        rec = load(record_path(self.d.repo_root, name))
        before = json.dumps(rec, sort_keys=True)
        seen, current, pending = rec.get("seen") or {}, _times(task), rec.get("pending") or {}
        missed, last = None, (missed_times(task.f.get("Late", "")) or [""])[-1]
        if self._passed(current["eta"], now):
            missed = current
        elif last != current["eta"] and self._passed(last, now):      # the owner wrote a new time before this pass
            missed = next((old for old in (pending, seen) if old.get("eta") == last), {"eta": last, "left": "", "why": ""})
        if missed and missed["eta"] not in rec.get("asked", []):
            rec["pending"] = dict(missed, tries=pending.get("tries", []) if pending.get("eta") == missed["eta"] else [])
        if rec.get("pending") and not self._passed(rec["pending"]["eta"], now):
            gone = rec.pop("pending")
            self.d.event("LATE_CHALLENGE_GIVEN_UP %s: no AI was free to answer about %s" % (name, gone["eta"]))
        if current["eta"]:
            rec["seen"] = current
        if json.dumps(rec, sort_keys=True) != before:
            self._save(name, rec)
        return rec

    # ---- one pass ------------------------------------------------------------------------
    def reap(self, now):
        """End what finished or hangs, also in a round that starts nothing. Returns what still runs."""
        return [name for name, rec in self._records() if rec.get("run") and not self._finish(name, rec, now)]

    def step(self, entries, now, quotas):
        busy = self.reap(now)
        for name, task, copy in entries:
            if (not task.f.get("ETA", "").strip() or not self._active(name, task, copy, now)
                    or not self.d.deps_met(task, entries)):      # a split parent waits for its parts
                continue
            rec = self._note(name, task, now)
            if rec.get("pending") and not rec.get("run") and not busy and self._begin(name, copy, rec, now, quotas):
                busy.append(name)

    def _begin(self, name, copy, rec, now, quotas):
        """Start the challenge. True = one runs now."""
        d, ask = self.d, rec["pending"]
        cwd = Path(copy["worktree"])
        path = cwd / "handoff" / "tasks" / (name + ".md")
        text = _read(path)                      # the owner may have changed or finished it since the list was read
        if not text:
            return False
        task = L.Task(name, text)
        if not self._active(name, task, copy, now) or ask["eta"] not in \
                [task.f.get("ETA", "").strip()] + missed_times(task.f.get("Late", ""))[-1:]:
            return False
        owner = d.registry.resolve(task.owner) or (d.state["auto_jobs"].get(name) or {}).get("agent") or ""
        agent = d.completion.review._reviewer(name, {"agent": owner, "review": {"failed": ask["tries"]}}, now, quotas, exclude=None)
        if not agent:
            return False                          # it stays pending until an AI is free
        note = cwd / ".local" / "late" / (name + ".md")
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(self._brief(name, task, ask, cwd), encoding="utf-8")
        if _read(path) != text:
            return False                          # changed while the brief was written: the next pass looks again
        log = d.repo_root / ".local" / "ai_watch" / ("%s-%s.log" % (agent, handle(name)))
        for old in (log, Path(str(log) + ".err")):
            old.unlink(missing_ok=True)           # an answer of an earlier miss must not be read again
        # Written before the start: if AI Watch dies here, the next pass waits for this one, not a second.
        ask["tries"].append(agent)
        rec["run"] = dict(ask, agent=agent, at=now.astimezone(UTC).isoformat(), log=str(log), pid=None)
        self._save(name, rec)
        try:
            proc = d._launch(agent, handle(name), d.registry.prompt("late_challenge", brief=note.as_posix()),
                             section="review", cwd=cwd)
        except OSError as e:
            d.event("LATE_CHALLENGE_FAILED %s: %s did not start: %s" % (name, agent, e))
            self._close(name, rec)
            return False
        d._procs[handle(name)] = proc
        d.hold_round(agent, "normal", now)
        pid = getattr(proc, "pid", None)
        rec["run"].update(pid=pid, born=self.procs.born(pid))
        self._save(name, rec)
        d.event("LATE_CHALLENGE %s: %s is asked why %s was missed" % (name, agent, ask["eta"]))
        return True

    def _brief(self, name, task, ask, cwd):
        def git(*args):
            rc, out, _ = self.d._default_git(*args, cwd=str(cwd))
            return out.strip()[:1500] if rc == 0 else ""
        tried = re.search(r"(?ms)^## Tried\n(.*?)(?=^## |\Z)", task.text)
        rows = [("Task", name), ("What was still left", ask["left"] or "not written"), ("Why it was left", ask["why"] or "not written"),
                ("Finish time that passed", ask["eta"]), ("Finish time now", task.f.get("ETA", "")),
                ("Missed before", task.f.get("Late", "")[-1000:] or "nothing"),
                ("Already tried", tried.group(1).strip()[-1500:] if tried else "nothing written"),
                ("Last commits", git("log", "-6", "--format=%h %cd %s", "--date=iso", "origin/main..HEAD") or "none"),
                ("Changed files", git("diff", "--stat=100", "origin/main...HEAD") or "none"),
                ("Not committed", git("status", "--short") or "nothing"),
                ("Task file, read more there", "handoff/tasks/%s.md" % name)]
        return "\n\n".join("## %s\n%s" % row for row in rows) + "\n"

    def _finish(self, name, rec, now):
        """Read the answer of a challenge that ended. False = it still runs."""
        run, d = rec["run"], self.d
        popen = d._procs.get(handle(name))
        late = now - dt.datetime.fromisoformat(run["at"]) >= TIMEOUT
        off = not d.registry.enabled(run["agent"])
        alive = self.procs.alive(run, popen)
        if not run.get("pid") and not late:       # AI Watch died between the note and the start: wait, do not guess
            return False
        if alive and not late and not off:
            return False
        if alive and not self.procs.stop(run, popen):
            return False
        d._procs.pop(handle(name), None)
        rc = popen.poll() if popen is not None and hasattr(popen, "poll") else None
        text, errors = _read(run["log"]), _read(run["log"] + ".err")
        unknown_end = popen is None and errors       # AI Watch started again meanwhile: no exit code, the error text tells
        if alive or rc or unknown_end or len(text) < 20:
            why = "provider is off" if off else "too slow" if late else "no answer"
            if not off:
                d.failover.record_outcome(run["agent"], handle(name), rc or 1, (errors + "\n" + text)[-1200:].strip() or why, now, tier="normal")
            d.event("LATE_CHALLENGE_FAILED %s: %s, %s" % (name, run["agent"], why))
            self._close(name, rec)
            return True
        rec["answer"] = {"eta": run["eta"], "agent": run["agent"], "at": now.astimezone(UTC).isoformat(),
                         "text": text[:MAX_ANSWER]}
        d.event("LATE_CHALLENGE_ANSWER %s: %s answered; the owner sees it with handoff.py check, renew or eta"
                % (name, run["agent"]))
        self._close(name, rec, answered=True)
        return True

    def _close(self, name, rec, answered=False):
        """End one try. The time is finished with an answer, or after the last try."""
        run = rec.pop("run")
        if answered or len(run["tries"]) >= MAX_TRIES:
            rec["asked"] = (rec.get("asked", []) + [run["eta"]])[-20:]
            if (rec.get("pending") or {}).get("eta") == run["eta"]:
                rec.pop("pending")
            if not answered:
                self.d.event("LATE_CHALLENGE_GIVEN_UP %s: %s gave no answer about %s" % (name, " and ".join(run["tries"]), run["eta"]))
        self._save(name, rec)
