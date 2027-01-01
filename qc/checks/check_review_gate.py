"""A hard task's PR waits as a draft until another AI approved it (user 2026-12-23, 2026-12-25).

Real git repository, real processes and the real config; the reviewer is a small fake script and `gh` is a
recorder, so no AI is called and no PR is touched.
"""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "tools"
TITLE = "Hard work merges only after another AI approved the change"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
sys.path.insert(0, str(F.CODE / "qc" / "checks"))

REVIEWER = '''import sys
from pathlib import Path
print(Path(sys.argv[1]).read_text())
'''


def _world(tmp, name, says, tier="hard", role=""):
    """A writer (claude) that ended its work, with an open PR; reviewers answer `says`."""
    import check_ai_completion as C
    w = C.World(tmp, name)
    base = Path(tmp) / name
    fake, w.says = base / "fake_reviewer.py", base / "says"
    fake.write_text(REVIEWER)
    w.says.write_text(says)
    for spec in w.reg.agents.values():
        spec["review"] = {"argv": ["{python}", str(fake), str(w.says), "{prompt}"]}
    w.gh = []
    w.d.completion.review.gh = lambda args, cwd: w.gh.append(args) or 0
    (w.repo / "code.py").write_text("x = 1\n")
    C._git(w.repo, "add", "code.py")
    C._git(w.repo, "commit", "-qm", "code")
    C._git(w.repo, "push", "-q", "origin", "claude/demo")
    w.start("ack")
    w.wait()
    w.jobs["demo"].update(tier=tier, awaiting_merge=True)
    if role:
        w.task.write_text(w.task.read_text().replace("Queue: auto", "Queue: auto\nRole: " + role), newline="\n")
    w.d._cloud_delivery = True
    w.pr(C, draft=False)
    return w, C


def _step(w, C, minute, quotas=None):
    got = w.d.check_auto_jobs(C.NOW + dt.timedelta(minutes=minute), quotas)
    return got


def _exhaustion(t, tmp, label):
    import handoff_lease as L

    w, C = _world(tmp, label, "code.py:1 wrong value\nVERDICT: CHANGES")
    gate = w.d.completion.review
    job = w.jobs["demo"]
    gate.max_rounds = 1
    previous = w.task.read_text(encoding="utf-8")
    if label == "deleted":
        C._git(w.repo, "rm", str(w.task))
        C._git(w.repo, "commit", "-qm", "writer removed its task")
        C._git(w.repo, "push", "-q", "origin", "HEAD")
        w.pr(C, draft=True)
    t.ok(any(action[0] == "review" for action in _step(w, C, 1)), label + " starts an independent reviewer")
    w.wait()
    if label in ("new-conversation", "new-head"):
        new = L.claim(previous, "claude", C.NOW, "auto-newer-writer", 45)
        if label == "new-head":
            other = w.repo.parent / "other"
            C._git(w.repo, "worktree", "add", "-q", "--detach", str(other), "HEAD")
            (other / "code.py").write_text("x = 2\n", encoding="utf-8")
            C._git(other, "commit", "-qam", "new writer moved origin")
            C._git(other, "push", "-q", "origin", "HEAD:refs/heads/claude/demo")
            new = previous
        else:
            w.task.write_text(new, encoding="utf-8")
        t.eq(_step(w, C, 2), [], label + " does not return a blocker or redispatch")
        t.eq(w.task.read_text(encoding="utf-8"), new, label + " leaves the task file untouched")
        t.ok(not any("NEEDS_PERSON" in event for event in w.events), label + " emits no stale notice")
    else:
        t.eq(_step(w, C, 2), [("blocked", "demo", "claude", "hard")], "a removed task becomes blocked")
        rc, restored, error = w.d._default_git("show", "origin/claude/demo:handoff/tasks/demo.md")
        t.ok(rc == 0 and "Waiting-for: person" in restored and "code.py:1 wrong value" in restored and "## Next" in restored,
             "exhaustion restores the task and publishes the review findings", restored or error)
        t.ok(any("NEEDS_PERSON demo" in event for event in w.events), "the restored blocker gets a notice")
    t.eq(job["review"].get("rounds"), 1, label + " consumes the CHANGES verdict")
    w.stop_all()


def _waiting_review(t, tmp):
    import handoff_lease as L

    w, C = _world(tmp, "waiting-review", "VERDICT: CHANGES")
    _step(w, C, 1)
    w.wait()
    job = w.jobs["demo"]
    reviewer = w.d._procs["demo-review"]
    w.task.write_text(L.set_field(w.task.read_text(encoding="utf-8"), "Waiting-for", "person"), encoding="utf-8")
    w.gh.clear()
    with patch.object(w.d.completion.procs, "alive", return_value=True), \
            patch.object(w.d.completion.procs, "stop", return_value=True) as stop, \
            patch.object(w.d, "_launch") as launch:
        t.eq(_step(w, C, 6), [], "a person wait holds an active review")
        t.eq(w.gh, [["pr", "ready", "7", "--undo"]], "the waiting hard PR is kept draft")
        t.ok("demo" in w.jobs and not stop.called, "a reviewer stays tracked before the timeout")
        _step(w, C, 30)
        t.eq(stop.call_args_list, [((job["review"], reviewer), {})], "a waiting review is stopped at its timeout")
        t.ok("demo" not in w.jobs and "demo-review" not in w.d._procs and not launch.called,
             "a timed-out reviewer is reaped without starting a writer or another reviewer")
    w.stop_all()


def pr(self, mod, draft):
    self.d._open_prs = {"claude/demo": {
        "number": 7, "headRefOid": mod._git(self.repo, "rev-parse", "HEAD").strip(), "isDraft": draft,
        "mergeable": "MERGEABLE", "labels": {"nodes": [{"name": "auto-merge"}]}}}


def run(t):
    import check_ai_completion as C
    from limitwatch.planner import parse_plan
    from limitwatch.quota import AgentQuota, QuotaBucket
    from limitwatch.review_gate import verdict, with_findings

    C.World.pr = pr

    # the answer
    t.eq(verdict("ok\n**VERDICT: APPROVE**\n"), "APPROVE", "a verdict in bold is read")
    t.eq(verdict("VERDICT: APPROVE\nmore\nVERDICT: CHANGES"), "CHANGES", "the last verdict counts")
    t.eq(verdict("I would approve this"), "", "an answer with no verdict line is no approval")
    twice = with_findings(with_findings("# a\n\n## Next\n1. go\n", "old", "codex", "s"), "## new\nb.py:1 x", "gemini", "s")
    t.ok(twice.count("## Review findings") == 1 and "old" not in twice and "b.py:1" in twice and "## Next" in twice,
         "the task keeps one current findings section", twice)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for label in ("new-conversation", "new-head", "deleted"):
            _exhaustion(t, tmp, label)
        _waiting_review(t, tmp)

        # a head that git cannot read yet is held too, and a Thai diff is readable
        w, _ = _world(tmp, "unread", "VERDICT: APPROVE")
        w.d._open_prs["claude/demo"]["headRefOid"] = "f" * 40
        got = _step(w, C, 1)
        t.ok(got == [] and w.gh == [["pr", "ready", "7", "--undo"]], "a change that cannot be read yet is held", repr((got, w.gh)))
        (w.repo / "code.py").write_text("x = 'สวัสดี'\n", encoding="utf-8")
        C._git(w.repo, "commit", "-qam", "thai")
        w.pr(C, draft=True)
        _step(w, C, 2)
        brief = (w.repo / ".local" / "review" / "demo.md").read_text(encoding="utf-8")
        t.ok("สวัสดี" in brief, "Thai text in the change reaches the reviewer", brief[-300:])
        w.wait()

        # approve: held, read by another vendor, released, and main moving on asks nothing new
        w, _ = _world(tmp, "approve", "fine\nVERDICT: APPROVE")
        got = _step(w, C, 1)
        r = w.jobs["demo"]["review"]
        t.ok(["pr", "ready", "7", "--undo"] in w.gh, "the PR is made a draft before the review", repr(w.gh))
        t.ok(got and got[0][0] == "review" and not w.reg.same_vendor(got[0][2], "claude"),
             "an AI of another vendor reads it", repr(got))
        brief = (w.repo / ".local" / "review" / "demo.md").read_text(encoding="utf-8")
        t.ok("code.py" in brief and "+x = 1" in brief, "the brief holds the changed file and its diff", brief[:300])
        w.pr(C, draft=True)
        w.wait()
        _step(w, C, 2)
        t.ok(r.get("approved") and "demo" in w.jobs, "the approval is kept with the job", repr((r, w.events[-3:])))
        w.gh.clear()
        got = _step(w, C, 3)
        t.ok(w.gh == [["pr", "ready", "7"]] and got == [], "an approved PR is marked ready once", repr((w.gh, got)))
        got = _step(w, C, 4)
        t.ok(len(w.gh) == 1 and got == [], "an old PR list right after that starts no repair", repr((w.gh, got)))
        w.pr(C, draft=False)
        w.gh.clear()
        C._git(w.repo, "checkout", "-q", "main")
        (w.repo / "other.py").write_text("y = 1\n")
        C._git(w.repo, "add", "other.py")
        C._git(w.repo, "commit", "-qm", "other")
        C._git(w.repo, "push", "-q", "origin", "main")
        C._git(w.repo, "checkout", "-q", "claude/demo")
        C._git(w.repo, "merge", "-q", "--no-edit", "main")
        w.pr(C, draft=False)
        got = _step(w, C, 20)
        t.ok(got == [] and w.gh == [], "merging main into the branch keeps the approval", repr((got, w.gh, w.events[-2:])))
        (w.repo / "code.py").write_text("x = 2\n")
        C._git(w.repo, "commit", "-qam", "new code")
        w.pr(C, draft=False)
        got = _step(w, C, 30)
        t.ok(got and got[0][0] == "review" and w.gh == [["pr", "ready", "7", "--undo"]],
             "new code after the approval is read again", repr((got, w.gh)))
        w.stop_all()

        # changes: the writer gets the findings; the third time a person decides
        w, _ = _world(tmp, "changes", "code.py:1 wrong value\nVERDICT: CHANGES")
        minute, seen = 1, []
        for _ in range(12):
            seen += _step(w, C, minute)
            w.wait()
            if "demo" not in w.jobs:
                break
            w.jobs["demo"]["awaiting_merge"] = True
            if not w.jobs["demo"].get("review", {}).get("pid"):
                if sum(action[0] == "review_fix" for action in seen) == 2:
                    import handoff_lease as L
                    w.task.write_text(L.release(w.task.read_text(encoding="utf-8"), C.NOW), encoding="utf-8")
                (w.repo / "code.py").write_text("x = %d\n" % (minute + 5))
                C._git(w.repo, "commit", "-qam", "fix %d" % minute)
                C._git(w.repo, "push", "-q", "origin", "HEAD:claude/demo")
            w.pr(C, draft=True)
            minute += 6
        kinds = [a[0] for a in seen]
        body = w.task.read_text(encoding="utf-8")
        t.ok("review_fix" in kinds and "code.py:1 wrong value" in body, "findings go to the writer in the task file", repr(seen))
        t.ok(kinds.count("review_fix") == 2 and kinds[-1] == "blocked" and "demo" not in w.jobs,
             "the third refusal stops the loop", repr(kinds))
        t.ok("Waiting-for: person" in body and "Queue: auto" not in body, "and waits for a person, out of the queue", body[:400])
        t.ok("Status: blocked" in body and "## Blocked" in body
             and any("NEEDS_PERSON demo" in event and "remaining review findings" in event for event in w.events),
             "review exhaustion records the person decision and emits a notice", repr(w.events[-5:]))
        remote_body = C._git(w.repo, "show", "origin/claude/demo:handoff/tasks/demo.md")
        t.contains(remote_body, "Waiting-for: person", "the exhausted review publishes its gate after the writer releases")
        t.ok(["pr", "ready", "7"] not in w.gh, "a refused PR is never marked ready", repr(w.gh))
        w.stop_all()

        # no verdict, then nobody left: the PR stays held
        w, _ = _world(tmp, "silent", "I looked at it")
        for minute in range(1, 14, 2):
            _step(w, C, minute)
            w.wait()
            w.pr(C, draft=True)
        failed = [e for e in w.events if e.startswith("REVIEW_FAILED")]
        t.ok(failed and any(e.startswith("NO_INDEPENDENT_REVIEW") for e in w.events)
             and ["pr", "ready", "7"] not in w.gh and "demo" in w.jobs,
             "no verdict is no approval, and the PR waits as a draft", repr(w.events[-5:]))
        w.stop_all()

        w, _ = _world(tmp, "alone", "VERDICT: APPROVE")
        w.reg.control_dir = Path(tmp) / "alone-switches"
        for agent in list(w.reg.agents):
            if not w.reg.same_vendor(agent, "claude"):
                w.reg.set_enabled(agent, False)
        got = _step(w, C, 1)
        t.ok(got and got[0][0] == "review" and got[0][2] == "claude"
             and any(e.startswith("REVIEW demo") and "fresh chat" in e for e in w.events),
             "no other vendor is free: a fresh chat of the strongest AI of the writer's own vendor reads it", repr((got, w.events[-2:])))
        w.pr(C, draft=True)
        w.wait()
        _step(w, C, 2)
        _step(w, C, 3)
        t.ok(w.gh[-1] == ["pr", "ready", "7"], "and its approval releases the PR", repr((w.gh, w.events[-3:])))
        w.stop_all()

        w, _ = _world(tmp, "nobody", "VERDICT: APPROVE")
        w.reg.control_dir = Path(tmp) / "nobody-switches"
        for agent in list(w.reg.agents):
            w.reg.set_enabled(agent, False)
        got = _step(w, C, 1)
        t.ok(got == [] and any(e.startswith("NO_INDEPENDENT_REVIEW") for e in w.events)
             and w.gh == [["pr", "ready", "7", "--undo"]], "nobody is free: the PR waits as a draft", repr((got, w.gh, w.events[-2:])))

        quota = AgentQuota("codex", "ok", [QuotaBucket("5h", 100.0, C.NOW + dt.timedelta(hours=5)),
                                          QuotaBucket("week", 89.0, C.NOW + dt.timedelta(days=2))],
                           observed_at=C.NOW)
        quotas = {"codex": quota}
        for name, enabled in (("review-quota", ()), ("review-fallback", ("codex", "gemini"))):
            w, _ = _world(tmp, name, "VERDICT: APPROVE")
            w.pr(C, draft=True)
            w.reg.control_dir = Path(tmp) / (name + "-switches")
            for agent in w.reg.agents:
                w.reg.set_enabled(agent, agent in enabled)
            w.d.round_need = lambda agent, tier, now: {"5h": 128.2, "week": 98.0} if agent == "codex" else {}
            got = _step(w, C, 1, quotas)
            t.ok(not any(e.startswith("WAIT_QUOTA demo:") for e in w.events),
                 name + " has no quota wait when reviewers are disabled or a fallback starts")
            if enabled:
                t.eq(got, [("review", "demo", "gemini", "hard")], "the fitting fallback starts independent review")
                w.wait()
                w.stop_all()
                continue
            t.eq(got, [], "disabled reviewers leave the draft waiting")
            w.reg.set_enabled("codex", True)
            w.reg.agents["codex"]["auto_roles"] = ["explorer"]
            t.eq(_step(w, C, 2, quotas), [], "an ineligible reviewer role leaves the draft waiting")
            w.reg.agents["codex"].pop("auto_roles", None)
            w.reg.agents["codex"]["max_parallel"] = 0
            t.eq(_step(w, C, 3, quotas), [], "a full reviewer slot leaves the draft waiting")
            t.ok(not any(e.startswith("WAIT_QUOTA demo:") for e in w.events),
                 "role and slot checks precede reviewer forecast wait reporting")
            w.reg.agents["codex"].pop("max_parallel", None)
            t.eq(w.d.completion.review._reviewer("demo", w.jobs["demo"], C.NOW, quotas, exclude=None), None,
                 "_reviewer returns only the selected agent or None for shared callers")
            for minute in (4, 5):
                t.eq(_step(w, C, minute, quotas), [], "the weekly forecast blocks independent review")
            waits = [e for e in w.events if e.startswith("WAIT_QUOTA demo:")]
            t.eq(len(waits), 1, "report the review quota wait once after earlier availability, role and slot waits")
            t.ok(bool(waits) and "codex week needs 98.0%" in waits[0] and "89.0% available" in waits[0]
                 and "no reviewer fits" in waits[0] and "5h" not in waits[0],
                 "the draft wait names only the reviewer's blocking window", repr(waits))
            w.stop_all()

        # work that needs no review goes on as before
        for name, tier, role in (("normal", "normal", ""), ("report", "hard", "explorer")):
            w, _ = _world(tmp, name, "VERDICT: CHANGES", tier=tier, role=role)
            got = _step(w, C, 1)
            t.ok(got == [] and w.gh == [] and "demo" in w.jobs, "%s work is not held" % name, repr((got, w.gh)))

        hard = w.d.task_prompt("fresh_resume", __import__("handoff_lease").Task("demo", C.TASK.replace("Queue: auto", "Queue: auto\nTier: hard")),
                               task="demo", task_file="f", board_line="b", agent="claude", head="h")
        t.ok("leave it a draft" in hard, "the writer of hard work is told to leave the PR a draft", hard[-300:])

    # parts of a split that touch the same file wait for each other
    def plan(*parts):
        rows = [dict({"goal": "g", "done": "d", "tier": "simple"}, **p) for p in parts]
        return {p["slug"]: p.get("after") for p in parse_plan(json.dumps(rows), ("simple", "normal", "hard"), 8)}
    got = plan({"slug": "part-a", "files": ["tools/x.py"]}, {"slug": "part-b", "files": [".\\Tools\\x.py"]}, {"slug": "part-c", "files": ["web/y.js"]})
    t.eq(got, {"part-a": None, "part-b": ["part-a"], "part-c": None}, "two parts on one file run one after the other, others side by side")
    got = plan({"slug": "part-a", "files": ["tools"]}, {"slug": "part-b", "files": ["tools/x.py"]}, {"slug": "part-c", "files": ["tools/x.py"], "after": ["part-b"]})
    t.eq(got, {"part-a": None, "part-b": ["part-a"], "part-c": ["part-b"]}, "a folder covers its files and a wait is not named twice")
