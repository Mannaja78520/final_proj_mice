"""No hard task merges before another AI has read its change (user 2026-12-23, 2026-12-25).

The rules asked for an independent review of hard work, but nothing started one: a hard PR merged as
soon as GitHub was green. Now AI Watch holds the PR of a tracked hard / architect task as a draft (GitHub does
not merge drafts), asks an advisor to read the diff (read only), and then
- APPROVE  -> marks the PR ready; the normal auto-merge goes on
- CHANGES  -> writes the findings into the task file and sends the writer back to them
- nobody can read it -> the PR waits as a draft; that is never a pass
Another vendor reads it when one is free. If none is, the strongest AI of the writer's own vendor does, in a
fresh chat that knows nothing of the work and has the role of an expert who argues against it.
The verdict belongs to the changed lines, so merging main into the branch does not ask for a new review.
Settings: config/ai_agents.json `review`, and the `review` argv of each agent.
"""
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

import handoff_lease as L

from .brief import build_review_brief
from .draft_only import is_draft_only
from .jobs import NO_WINDOW
from .pinger import _resolve_exe

UTC = dt.timezone.utc
VERDICT = re.compile(r"(?im)^\W*VERDICT\W+(APPROVE|CHANGES)\b")
REPORT_ROLES = ("explorer", "qa-runner", "reviewer", "planner")
# Rebuilt by a tool, or notes about the work: not what a reviewer has to approve.
NOT_REVIEWED = (":(exclude)handoff/tasks", ":(exclude)docs/systems", ":(exclude)docs/CHANGELOG.md")
HEADING = "## Review findings"


def _iso(t):
    return t.astimezone(UTC).isoformat()


def _gh(args, cwd):
    exe = _resolve_exe("gh")
    if not exe:
        return 127
    try:
        return subprocess.run([exe] + args, cwd=str(cwd), stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=60, creationflags=NO_WINDOW).returncode
    except (OSError, subprocess.TimeoutExpired):
        return 1


def verdict(answer):
    """APPROVE, CHANGES or "" (no clear verdict is never an approval). The last one counts."""
    found = VERDICT.findall(answer or "")
    return found[-1].upper() if found else ""


def with_findings(text, findings, who, stamp):
    """The task text with one current `## Review findings` section."""
    text = re.sub(r"(?ms)^%s\n.*?(?=^## |\Z)" % re.escape(HEADING), "", text).rstrip("\n")
    body = re.sub(r"(?m)^#", " #", findings.strip())          # a heading inside would end the section
    return "%s\n\n%s\nBy %s, %s. Fix each one, or write here why it is wrong.\n\n%s\n" % (text, HEADING, who, stamp, body)


class ReviewGate:
    def __init__(self, dispatcher, procs):
        self.d = dispatcher
        self.procs = procs
        cfg = dispatcher.registry.cfg.get("review") or {}
        self.tiers = tuple(cfg.get("tiers") or ())
        self.minutes = float(cfg.get("timeout_minutes", 20))
        self.retry_minutes = float(cfg.get("retry_minutes", 30))
        self.max_rounds = int(cfg.get("max_rounds", 3))
        self.strongest = list(cfg.get("own_vendor_order") or ())
        self.gh = _gh

    # ---- which work, which change ---------------------------------------------------
    def wanted(self, tier, role=""):
        return tier in self.tiers and (role or "").strip().lower() not in REPORT_ROLES

    def _task_file(self, name, job):
        return Path(job.get("cwd") or self.d.repo_root) / "handoff" / "tasks" / (name + ".md")

    def _wanted_job(self, name, job):
        path = self._task_file(name, job)
        role = L.Task(name, path.read_text(encoding="utf-8")).f.get("Role", "") if path.is_file() else ""
        return self.wanted(job.get("tier"), role)

    def _diff(self, job, oid, *extra):
        rc, out, _ = self.d._default_git("diff", *extra, "origin/main...%s" % oid, "--", ".", *NOT_REVIEWED,
                                         cwd=job.get("cwd"))
        return out if rc == 0 else None

    def mark(self, job, pr):
        """Names the changed lines of the PR's head; "" when they cannot be read yet."""
        r, oid = job.setdefault("review", {}), pr.get("headRefOid")
        if oid and r.get("oid") != oid:
            diff = self._diff(job, oid)
            if diff is None:
                return ""
            lines = [ln for ln in diff.splitlines() if ln[:1] in "+-"]
            r.update(oid=oid, mark=hashlib.sha1("\n".join(lines).encode("utf-8")).hexdigest())
        return r.get("mark", "") if oid else ""

    # ---- hold and release ------------------------------------------------------------
    def hold(self, name, job, pr, now):
        """Keep the PR a draft until it is approved. Asked again after a while if somebody marks it ready."""
        r = job.setdefault("review", {})
        if pr.get("isDraft") or not pr.get("number"):
            return
        asked = r.get("hold_at")
        if asked and now - dt.datetime.fromisoformat(asked) < dt.timedelta(minutes=5):
            return                                  # the PR list may be older than our last call
        r["hold_at"] = _iso(now)
        ok = self.gh(["pr", "ready", str(pr["number"]), "--undo"], self.d.repo_root) == 0
        self.d.event("%s %s: PR %s" % ("REVIEW_HOLD" if ok else "REVIEW_HOLD_FAILED", name, pr["number"]))

    def hold_running(self, name, job, pr, now):
        """The writer still runs but its PR is open: GitHub could merge it before the review starts."""
        if pr and is_draft_only(job.get("branch")):
            job.setdefault("review", {})
            self.hold(name, job, pr, now)
        elif pr and self._wanted_job(name, job):
            mark = self.mark(job, pr)
            if not mark or job["review"].get("approved") != mark:
                self.hold(name, job, pr, now)

    # ---- one pass ---------------------------------------------------------------------
    def step(self, name, job, pr, now, quotas):
        """None = go on with the merge; a list = the merge waits (its items are the actions taken)."""
        if is_draft_only(job.get("branch")) or not self._wanted_job(name, job):
            return None                             # a draft-only PR is never marked ready
        mark = self.mark(job, pr)
        r = job["review"]
        if not mark:                                 # not fetched yet: unread is never let through
            self.hold(name, job, pr, now)
            return []
        if r.get("approved") == mark:
            if not pr.get("isDraft"):
                return None
            asked = r.get("ready_at")                # the PR list may be older than our last call
            if not asked or now - dt.datetime.fromisoformat(asked) >= dt.timedelta(minutes=5):
                r["ready_at"] = _iso(now)
                ok = self.gh(["pr", "ready", str(pr.get("number"))], self.d.repo_root) == 0
                self.d.event("%s %s: PR %s" % ("REVIEW_RELEASE" if ok else "REVIEW_RELEASE_FAILED", name, pr.get("number")))
            return []
        self.hold(name, job, pr, now)
        pending = r.get("pending_changes")
        if pending:
            if pending["oid"] == r["oid"]:
                return self._apply_changes(name, job, now, quotas)
            r.pop("pending_changes")
        if r.get("pid"):
            key = name + "-review"
            popen = self.d._procs.get(key)
            alive = self.procs.alive(r, popen)
            old = r.get("reading") != mark
            late = now - dt.datetime.fromisoformat(r["at"]) >= dt.timedelta(minutes=self.minutes)
            if alive and not old and not late:
                return []
            if alive and not self.procs.stop(r, popen):
                return []
            self.d._procs.pop(key, None)
            r["pid"] = None
            if not old:
                return self._finish(name, job, mark, now, quotas, late=alive,
                                    rc=popen.poll() if popen is not None and hasattr(popen, "poll") else None)
        return self._begin(name, job, mark, now, quotas)

    def _reviewer(self, name, job, now, quotas, exclude="review", quota_blocks=None):
        d, r = self.d, job["review"]
        reg = d.registry
        wrote = list(dict.fromkeys((job.get("writers") or []) + [job["agent"]]))
        free = []
        for a in reg.prefer_order("hard"):
            if ("review" not in (reg.get(a) or {}) or a in r.get("failed", []) or not reg.takes(a, "reviewer")
                    or not d._is_ready(a, now, quotas)
                    or not d.has_capacity(a, now, quotas, exclude and name + "-" + exclude, "normal", check_round=False)):
                continue
            windows = tuple(d.round_blockers(a, "normal", (quotas or {}).get(a), now))
            if not windows:
                free.append(a)
            elif quota_blocks is not None:
                quota_blocks[a] = windows
        # one that wrote nothing, then one that wrote only before a hand-over, then a fresh chat of the writer's own
        def rank(a):
            own = reg.same_vendor(a, job["agent"])
            strong = self.strongest.index(a) if own and a in self.strongest else len(self.strongest)
            return own, any(reg.same_vendor(a, w) for w in wrote), strong
        return min(free, key=rank, default=None)

    def _begin(self, name, job, mark, now, quotas):
        d, r = self.d, job["review"]
        quota_blocks = {}
        agent = self._reviewer(name, job, now, quotas, quota_blocks=quota_blocks)
        if not agent:
            d.report_quota_wait(name, r, quota_blocks, "reviewer")
            if r.get("nobody") != mark:
                r["nobody"] = mark
                d.event("NO_INDEPENDENT_REVIEW %s: no AI is free to read the change of %s; its PR waits as a draft"
                        % (name, job["agent"]))
            failed_at = r.get("failed_at")
            if failed_at and now - dt.datetime.fromisoformat(failed_at) >= dt.timedelta(minutes=self.retry_minutes):
                r.pop("failed", None)
                r.pop("failed_at", None)
            return []
        cwd, rel = Path(job.get("cwd") or d.repo_root), "handoff/tasks/%s.md" % name
        names = self._diff(job, r["oid"], "--name-only") or ""
        brief = build_review_brief(cwd, rel, diff_text=self._diff(job, r["oid"]) or "", changed_files=names.split("\n"))
        note = cwd / ".local" / "review" / (name + ".md")
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(brief["text"], encoding="utf-8")
        prompt = d.registry.prompt("review", brief=note.as_posix(), task_file=rel)
        log = d.repo_root / ".local" / "ai_watch" / ("%s-%s-review.log" % (agent, name))
        try:
            proc = d._launch(agent, name + "-review", prompt, section="review", cwd=cwd)
        except OSError as e:
            r.setdefault("failed", []).append(agent)
            r["failed_at"] = _iso(now)
            d.event("REVIEW_FAILED %s: %s did not start: %s" % (name, agent, e))
            return []
        d._procs[name + "-review"] = proc
        d.hold_round(agent, "normal", now)
        r.update(agent=agent, pid=getattr(proc, "pid", None), log=str(log), at=_iso(now), reading=mark,
                 born=self.procs.born(getattr(proc, "pid", None)))
        r.pop("nobody", None)
        own = " in a fresh chat: no other vendor is free" if d.registry.same_vendor(agent, job["agent"]) else ""
        d.event("REVIEW %s: %s reads the change of %s%s" % (name, agent, job["agent"], own))
        return [("review", name, agent, job.get("tier"))]

    def _finish(self, name, job, mark, now, quotas, late, rc):
        d, r = self.d, job["review"]
        try:
            answer = Path(r["log"]).read_text(encoding="utf-8", errors="replace")
            errors = Path(r["log"] + ".err").read_text(encoding="utf-8", errors="replace")
        except OSError:
            answer = errors = ""
        said, who = "" if late or rc else verdict(answer), r["agent"]
        self._record(name, job, said or "NONE", now)
        if not said:
            why = "too slow" if late else "no verdict"
            d.failover.record_outcome(who, name + "-review", rc or 1, errors or answer[-1200:] or why, now, tier="normal")
            r.setdefault("failed", []).append(who)
            r["failed_at"] = _iso(now)
            d.event("REVIEW_FAILED %s: %s, %s" % (name, who, why))
            return self._begin(name, job, mark, now, quotas)
        r.pop("failed", None)
        r.pop("failed_at", None)
        if said == "APPROVE":
            r["approved"] = mark
            r.pop("ready_at", None)
            d.event("REVIEW_OK %s: %s approved the change of %s" % (name, who, job["agent"]))
            return []
        r["rounds"] = int(r.get("rounds") or 0) + 1
        r["pending_changes"] = {"oid": r["oid"], "findings": answer[-6000:], "agent": who}
        return self._apply_changes(name, job, now, quotas)

    def _apply_changes(self, name, job, now, quotas):
        d, r = self.d, job["review"]
        pending = r["pending_changes"]
        stuck = r["rounds"] >= self.max_rounds
        path = self._task_file(name, job)

        def write_findings(file, source, original):
            current = file.read_text(encoding="utf-8") if file.is_file() else None
            if current != original:
                return False
            text = with_findings(source, pending["findings"], pending["agent"], L.stamp(now))
            if stuck:
                text = L.release(text, now, done=False)
                for field, value in (("Status", "blocked"), ("Queue", ""), ("Queue-reason", "review disagreement"),
                                     ("Waiting-for", "person"), ("Updated", L.stamp(now))):
                    text = L.set_field(text, field, value)
                text = (text.rstrip() + "\n\n## Blocked\n"
                        "- Decision: Resolve the remaining review findings before resuming.\n"
                        "- Step: Obtain approval for the draft pull request.\n"
                        "- Evidence: %d independent reviews requested changes. See ## Review findings.\n" % r["rounds"])

            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(text.encode("utf-8"))
            return True

        lock = d.repo_root / ".local" / "handoff_locks" / (name + ".lock")
        lock.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return []
        try:
            if stuck:
                result = d.completion.checkpoint(job, now, "REVIEW_STUCK", reviewed_head=pending["oid"],
                                                 update_task=write_findings)
                if result is None:
                    return []
            else:
                reviewed = d.completion.reviewed_task(job, path, pending["oid"])
                if reviewed is None or not write_findings(path, *reviewed):
                    return []
        finally:
            os.close(fd)
            lock.unlink(missing_ok=True)
        r.pop("pending_changes")
        if stuck:
            d.notice_person(L.Task(name, path.read_text(encoding="utf-8")), local_path=path)
            d.state["auto_jobs"].pop(name, None)
            d.event("REVIEW_STUCK %s: %d reviews asked for changes; its PR stays a draft for a person" % (name, r["rounds"]))
            return [("blocked", name, job["agent"], job.get("tier"))]
        d.event("REVIEW_CHANGES %s: %s found problems; %s goes back to them" % (name, pending["agent"], job["agent"]))
        job.pop("awaiting_merge", None)
        job["note"] = ("An independent review asked for changes: read %s in the task file first. Fix each finding or "
                       "write there why it is wrong, then push. Leave the PR a draft." % HEADING.strip("# "))
        return d.completion._start_next(name, job, job["agent"], now, quotas, "REVIEW_FIX")

    def _record(self, name, job, said, now):
        r = job["review"]
        path = self.d.repo_root / ".local" / "ai_watch" / "reviews.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": _iso(now), "task": name, "writer": job["agent"], "reviewer": r["agent"],
                                "own_vendor": self.d.registry.same_vendor(r["agent"], job["agent"]),
                                "head": r.get("oid"), "verdict": said, "log": r.get("log")}) + "\n")
