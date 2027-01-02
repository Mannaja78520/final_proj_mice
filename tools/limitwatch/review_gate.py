"""No hard task merges before another AI has read its change (user 2026-12-23, 2026-12-25).

The rules asked for an independent review of hard work, but nothing started one: a hard PR merged as
soon as GitHub was green. Now AI Watch holds the PR of a tracked hard / architect task as a draft (GitHub does
not merge drafts), asks an advisor to read the diff (read only), and then
- APPROVE  -> marks the PR ready; the normal auto-merge goes on
- CHANGES  -> writes the findings into the task file and sends the writer back to them
- nobody can read it -> the PR waits as a draft; that is never a pass
Another vendor reads it when one is free. If none is, the strongest AI of the writer's own vendor does, in a
fresh chat that knows nothing of the work and has the role of an expert who argues against it.
The verdict belongs to the exact PR head. Auto-merge checks the published verdict before squashing.
Settings: config/ai_agents.json `review`, and the `review` argv of each agent.
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import handoff_lease as L
import handoff_live as HL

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
        self.exact_head_ready = HL.exact_head_ready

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
        """Return the PR head when the reviewer can read its diff."""
        r, oid = job.setdefault("review", {}), pr.get("headRefOid")
        if oid and r.get("mark") != oid:
            if self._diff(job, oid) is None:
                return ""
            r.update(oid=oid, mark=oid)
        return oid or ""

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
                self.publish(name, job, pr, "pending")

    def publish(self, name, job, pr, verdict):
        """Register the review gate on GitHub, then publish approval for the reviewed SHA."""
        r, number = job["review"], pr.get("number")
        if not number:
            return False
        published = r.get("published") or {}
        if published.get("pr") == number and (verdict == "pending" or published.get("verdict") == verdict):
            return True
        message = "AI Watch independent review is required." if verdict == "pending" else (
            "AI Watch independent review approved commit `%s`." % verdict)
        body = "<!-- ai-watch-review:%s -->\n%s" % (verdict, message)
        if self.gh(["pr", "comment", str(number), "--body", body], self.d.repo_root) != 0:
            self.d.event("REVIEW_PUBLISH_FAILED %s: PR %s" % (name, number))
            return False
        r["published"] = {"pr": number, "verdict": verdict}
        return True

    # ---- one pass ---------------------------------------------------------------------
    def step(self, name, job, pr, now, quotas):
        """None = go on with the merge; a list = the merge waits (its items are the actions taken)."""
        if is_draft_only(job.get("branch")) or not self._wanted_job(name, job):
            return None                             # a draft-only PR is never marked ready
        mark = self.mark(job, pr)
        r = job["review"]
        if not mark:                                 # not fetched yet: unread is never let through
            self.hold(name, job, pr, now)
            self.publish(name, job, pr, "pending")
            return []
        if r.get("approved") == mark:
            if not pr.get("isDraft"):
                return None if self.publish(name, job, pr, mark) else []
            asked = r.get("ready_at")                # the PR list may be older than our last call
            if not asked or now - dt.datetime.fromisoformat(asked) >= dt.timedelta(minutes=5):
                if not self.exact_head_ready(self.d.repo_root, pr.get("number"), pr.get("headRefOid")):
                    return []
                r["ready_at"] = _iso(now)
                if not self.publish(name, job, pr, mark):
                    return []
                ok = self.gh(["pr", "ready", str(pr.get("number"))], self.d.repo_root) == 0
                self.d.event("%s %s: PR %s" % ("REVIEW_RELEASE" if ok else "REVIEW_RELEASE_FAILED", name, pr.get("number")))
            return []
        self.hold(name, job, pr, now)
        self.publish(name, job, pr, "pending")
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
            self._drop_snapshot(r)
        return self._begin(name, job, mark, now, quotas)

    def _drop_snapshot(self, r):
        snap = r.pop("snapshot", None)
        if snap:
            shutil.rmtree(snap, ignore_errors=True)

    def _snapshot(self, job, oid):
        """Materialize an immutable directory of `oid` with no .git link so the reviewer never reads mutable worker state."""
        cwd = Path(job.get("cwd") or self.d.repo_root)
        base = self.d.repo_root / ".local" / "ai_watch" / "review_snapshots"
        base.mkdir(parents=True, exist_ok=True)
        snap = Path(tempfile.mkdtemp(dir=str(base), prefix="%s-" % oid[:12]))
        idx = base / (snap.name + ".index")
        env = dict(os.environ, GIT_INDEX_FILE=str(idx))
        prefix = snap.resolve().as_posix().rstrip("/") + "/"
        try:
            for cmd in (["git", "read-tree", oid], ["git", "checkout-index", "-a", "-f", "--prefix=" + prefix]):
                p = subprocess.run(cmd, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL, capture_output=True,
                                   text=True, timeout=120, creationflags=NO_WINDOW)
                if p.returncode != 0:
                    raise OSError((p.stderr or p.stdout or "git snapshot failed").strip())
        except (OSError, subprocess.TimeoutExpired):
            shutil.rmtree(snap, ignore_errors=True)
            return None
        finally:
            idx.unlink(missing_ok=True)
        return snap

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
        self._drop_snapshot(r)
        snap = self._snapshot(job, r["oid"])
        if not snap:
            d.event("REVIEW_FAILED %s: could not snapshot %s" % (name, r["oid"][:12]))
            return []
        names = self._diff(job, r["oid"], "--name-only") or ""
        brief = build_review_brief(snap, rel, diff_text=self._diff(job, r["oid"]) or "", changed_files=names.split("\n"))
        snap_note = snap / ".local" / "review" / (name + ".md")
        snap_note.parent.mkdir(parents=True, exist_ok=True)
        snap_note.write_text(brief["text"], encoding="utf-8")
        note = cwd / ".local" / "review" / (name + ".md")
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(brief["text"], encoding="utf-8")
        prompt = d.registry.prompt("review", brief=snap_note.as_posix(), task_file=rel)
        log = d.repo_root / ".local" / "ai_watch" / ("%s-%s-review.log" % (agent, name))
        try:
            proc = d._launch(agent, name + "-review", prompt, section="review", cwd=snap)
        except OSError as e:
            shutil.rmtree(snap, ignore_errors=True)
            r.setdefault("failed", []).append(agent)
            r["failed_at"] = _iso(now)
            d.event("REVIEW_FAILED %s: %s did not start: %s" % (name, agent, e))
            return []
        d._procs[name + "-review"] = proc
        d.hold_round(agent, "normal", now)
        r.update(agent=agent, pid=getattr(proc, "pid", None), log=str(log), at=_iso(now), reading=mark,
                 snapshot=str(snap), born=self.procs.born(getattr(proc, "pid", None)))
        r.pop("nobody", None)
        own = " in a fresh chat: no other vendor is free" if d.registry.same_vendor(agent, job["agent"]) else ""
        d.event("REVIEW %s: %s reads the change of %s%s" % (name, agent, job["agent"], own))
        return [("review", name, agent, job.get("tier"))]

    def _finish(self, name, job, mark, now, quotas, late, rc):
        d, r = self.d, job["review"]
        self._drop_snapshot(r)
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
        path = self._task_file(name, job)
        if path.is_file():
            text = with_findings(path.read_text(encoding="utf-8"), answer[-6000:], who, L.stamp(now))
            if r["rounds"] >= self.max_rounds:                    # out of the queue, or it would start again
                if d.registry.resolve(L.Task(name, text).owner) == job["agent"]:
                    text = L.release(text, now, done=False)
                for field, value in (("Queue", ""), ("Queue-reason", "review disagreement"), ("Waiting-for", "person")):
                    text = L.set_field(text, field, value)
            path.write_bytes(text.encode("utf-8"))
        if r["rounds"] >= self.max_rounds:
            d.state["auto_jobs"].pop(name, None)
            d.event("REVIEW_STUCK %s: %d reviews asked for changes; its PR stays a draft for a person" % (name, r["rounds"]))
            return [("blocked", name, job["agent"], job.get("tier"))]
        d.event("REVIEW_CHANGES %s: %s found problems; %s goes back to them" % (name, who, job["agent"]))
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
