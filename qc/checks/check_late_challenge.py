"""A missed finish time is challenged once by another AI, and the owner sees the answer (user 2026-12-27).

Real git repository and real processes; the challenger is a small fake script, so no AI is called.
"""
import contextlib
import datetime as dt
import io
import sys
import tempfile
import types
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "A missed finish time gets one challenge from another AI"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
sys.path.insert(0, str(F.CODE / "qc" / "checks"))

CHALLENGER = '''import sys, time
from pathlib import Path
says = Path(sys.argv[1]).read_text()
if says == "hang":
    time.sleep(120)
if says == "fail":
    print("broken tool", file=sys.stderr)
    sys.exit(1)
print(says)
'''
SAYS = "Stuck in code.py:1. Change the method: drop the retry loop and test one case."


def _world(tmp, name, says=SAYS):
    import check_ai_completion as C
    w = C.World(tmp, name)
    base = Path(tmp) / name
    fake, w.says = base / "challenger.py", base / "says"
    fake.write_text(CHALLENGER)
    w.says.write_text(says)
    for spec in w.reg.agents.values():
        spec["review"] = {"argv": ["{python}", str(fake), str(w.says), "{prompt}"]}
    return w


def _task(C, eta="2026-12-11 04:00", late="", **more):
    import handoff_lease as L
    text = C.TASK
    fields = {"Owner": "claude", "Lease-until": "2026-12-11 23:00 +0700", "ETA": eta, "Late": late,
              "Left": "the retry loop", "ETA-why": "the test hangs"}
    for key, value in {**fields, **more}.items():
        text = L.set_field(text, key, value)
    return L.Task("demo", text)


def run(t):
    import check_ai_completion as C
    import handoff
    import handoff_lease as L
    from limitwatch import late_challenge as LC
    from limitwatch.watcher import Watcher

    def step(w, minute, task=None, copy=None):
        """One AI Watch pass; the task file on disk is the owner's newest one."""
        task = task or _task(C)
        w.task.write_text(task.text, encoding="utf-8", newline="\n")
        entry = dict({"text": task.text, "source": "worktree", "branch": "claude/demo", "path": str(w.task),
                      "worktree": str(w.repo)}, **(copy or {}))
        w.d.late.step([("demo", task, entry)], C.NOW + dt.timedelta(minutes=minute), None)
        return LC.load(LC.record_path(w.repo, "demo"))

    def started(w):
        return sum(e.startswith("LATE_CHALLENGE demo:") for e in w.events)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # one miss: asked once, by another vendor, with the three things the owner wrote
        w = _world(tmp, "once")
        rec = step(w, 0)
        t.ok(started(w) == 0 and rec["seen"]["eta"] == "2026-12-11 04:00", "nothing is asked before the time passed", repr(rec))
        rec = step(w, 1)
        agent = rec.get("run", {}).get("agent")
        t.ok(started(w) == 1 and agent and not w.reg.same_vendor(agent, "claude"), "another AI is asked when the time passed", repr(rec))
        brief = (w.repo / ".local" / "late" / "demo.md").read_text(encoding="utf-8")
        t.ok(all(s in brief for s in ("the retry loop", "the test hangs", "2026-12-11 04:00")),
             "the challenger gets what is left, why, and the time", brief)
        w.wait()
        rec = step(w, 2)
        t.ok(rec.get("answer", {}).get("text") == SAYS and "run" not in rec, "the answer is kept", repr(rec))
        for minute in (3, 4, 5):
            step(w, minute)
        t.eq(started(w), 1, "the same missed time is never challenged again")
        moved = _task(C, "2026-12-11 04:30", "missed 2026-12-11 04:00: the test hangs")
        step(w, 6, moved)
        t.eq(started(w), 1, "a new time that has not passed asks nothing")
        t.ok(LC.answer_for(w.repo, "demo", "2026-12-11 04:30", moved.f["Late"], C.NOW + dt.timedelta(minutes=6)), "the answer still shows after the owner wrote a new time")
        t.ok(not LC.answer_for(w.repo, "demo", "2026-12-11 06:00", moved.f["Late"] + " / missed 2026-12-11 04:30: x", C.NOW),
             "an answer about an older miss is not shown")
        w.says.write_text("Second answer: split the test in two.")
        step(w, 31, moved)
        t.eq(started(w), 2, "the next missed time gets its own challenge")
        t.ok(not LC.answer_for(w.repo, "demo", "2026-12-11 04:30", moved.f["Late"], C.NOW + dt.timedelta(minutes=31)),
             "an older answer is not shown for the new miss")
        w.wait()
        step(w, 32, moved)

        # what the owner reads
        keep, handoff.ROOT = handoff.ROOT, w.repo
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                handoff._show_challenge("demo", moved.text)
        finally:
            handoff.ROOT = keep
        t.ok("Second answer" in out.getvalue() and SAYS not in out.getvalue(), "handoff.py shows the newest answer to the owner", out.getvalue())

        # the owner wrote a new time before AI Watch looked
        w = _world(tmp, "moved")
        step(w, 0)
        rec = step(w, 5, moved)
        t.ok(started(w) == 1 and rec["run"]["eta"] == "2026-12-11 04:00", "a time that was replaced late is still challenged", repr(rec))
        w.wait()

        w = _world(tmp, "never-seen")
        rec = step(w, 5, moved)
        t.ok(started(w) == 1 and rec["run"]["eta"] == "2026-12-11 04:00", "also when AI Watch was off while it passed", repr(rec))
        w.wait()

        # nobody works on it, or it waits for something: no challenge
        for label, task, copy in (
                ("no live lease", _task(C, **{"Lease-until": "2026-12-11 03:00 +0700"}), None),
                ("blocked", _task(C, Status="blocked"), None),
                ("waiting", _task(C, **{"Waiting-for": "the user"}), None),
                ("paused", _task(C, Queue="paused"), None),
                ("unsure copy", _task(C), {"unsure": True}),
                ("files on another PC", _task(C), {"worktree": ""}),
                ("split parent waits for its parts", _task(C, After="demo-part"), None),
                ("no time", _task(C, "unknown"), None),
                ("missed two days ago", _task(C, "2026-12-09 04:00"), None)):
            w = _world(tmp, "skip-" + label.replace(" ", "-"))
            rec = step(w, 1, task, copy)
            t.ok(started(w) == 0 and "pending" not in rec, "no challenge: " + label, repr(rec))

        w = _world(tmp, "skip-person")
        w.d.waits_for_person = lambda branch: branch == "claude/demo"
        step(w, 1)
        t.eq(started(w), 0, "no challenge: only a person can go on")
        for label, pr, want in (("ready pull request waits for CI", {"mergeable": "MERGEABLE"}, 0),
                                ("conflicting pull request needs work", {"mergeable": "CONFLICTING"}, 1)):
            w = _world(tmp, "pr-%d" % want)
            w.d._open_prs = {"claude/demo": pr}
            step(w, 1)
            t.eq(started(w), want, "open pull request: " + label)
            w.wait()
        w = _world(tmp, "pr-other-checkout")
        w.d._open_prs = {"claude/demo": {"mergeable": "MERGEABLE"}}
        step(w, 1, copy={"branch": "main"})
        t.eq(started(w), 0, "ready pull request: found by the branch of the task, not of the checkout")
        w = _world(tmp, "skip-quota")
        w.d.state["limited"] = {"claude": (C.NOW + dt.timedelta(hours=2)).isoformat()}
        step(w, 1)
        t.eq(started(w), 0, "no challenge: its AI is out of quota")
        w = _world(tmp, "skip-paused-late")
        brief = w.d.late._brief

        def paused_meanwhile(*a):
            w.task.write_text(_task(C, Queue="paused").text, encoding="utf-8", newline="\n")
            return brief(*a)
        w.d.late._brief = paused_meanwhile
        step(w, 1)
        t.eq(started(w), 0, "no challenge: the owner paused it while the brief was written")
        w = _world(tmp, "capacity")
        asked = []
        real = w.d.has_capacity
        w.d.has_capacity = lambda a, now, quotas=None, exclude=None, tier=None, **k: asked.append(exclude) or real(a, now, quotas, exclude, tier, **k)
        step(w, 1)
        t.ok(asked and set(asked) == {None}, "a real task named demo-review still counts as work", repr(asked))
        w.wait()
        w = _world(tmp, "skip-deleted")
        w.task.unlink()
        w.d.late.step([("demo", _task(C), {"text": _task(C).text, "worktree": str(w.repo), "branch": "claude/demo"})],
                      C.NOW + dt.timedelta(minutes=1), None)
        t.eq(started(w), 0, "no challenge: the owner removed the task file")

        # a challenger that fails: one other AI, then it stops
        w = _world(tmp, "fail", "fail")
        first = step(w, 1)["run"]["agent"]
        w.wait()
        second = step(w, 2).get("run", {}).get("agent")
        t.ok(second and second != first, "a failed challenger is replaced by another AI", repr((first, second)))
        w.wait()
        rec = step(w, 3)
        step(w, 4)
        t.ok(started(w) == 2 and "pending" not in rec and any(e.startswith("LATE_CHALLENGE_GIVEN_UP") for e in w.events),
             "after two failures it gives up", repr((rec, w.events[-3:])))

        w = _world(tmp, "nobody-free")
        w.d.completion.review._reviewer = lambda *a, **k: None
        step(w, 1)
        rec = step(w, 25 * 60, _task(C, **{"Lease-until": "2026-12-12 23:00 +0700"}))
        t.ok("pending" not in rec and any("no AI was free" in e for e in w.events), "a miss nobody could answer ends with an event", repr(w.events))

        # it uses capacity while it runs, is not started twice, and is stopped when too slow or switched off
        w = _world(tmp, "slow", "hang")
        w.reg.control_dir = Path(tmp) / "slow-switches"
        try:
            agent = step(w, 1)["run"]["agent"]
            t.eq(w.d.late.running_on(agent), ["demo"], "a running challenge counts as work of that AI")
            step(w, 2)
            t.eq(started(w), 1, "a running challenge is not started twice")
            watch = types.SimpleNamespace(cfg={}, state={}, dispatcher=types.SimpleNamespace(
                state={}, late=w.d.late, completion=types.SimpleNamespace(inbox=lambda: Path(tmp) / "no-inbox"),
                discover_tasks=lambda now: [], _unsure_reason=""))
            t.eq(Watcher.has_active_work(watch, C.NOW), True, "AI Watch does not stop itself while a challenge runs")
            proc = w.d._procs["@late/demo"]
            rec = step(w, 25)
            t.ok(proc.poll() is not None and rec["run"]["agent"] != agent, "a challenger that takes over 20 minutes is replaced", repr(rec))
            proc = w.d._procs["@late/demo"]
            w.reg.set_enabled(rec["run"]["agent"], False)
            w.d.discover_tasks = lambda *a, **k: setattr(w.d, "_unsure_reason", "GitHub is away") or []
            w.d.auto_dispatch(C.NOW + dt.timedelta(minutes=26))
            t.ok(proc.poll() is not None, "switching the provider off stops its challenge, also while GitHub is away")
        finally:
            w.stop_all()

        # AI Watch died between the note and the start: no second one at once
        w = _world(tmp, "crash")
        rec = step(w, 0)
        run_ = {"eta": "2026-12-11 04:00", "left": "", "why": "", "tries": ["codex"], "agent": "codex", "pid": None,
                "at": (C.NOW + dt.timedelta(minutes=1)).isoformat(), "log": str(Path(tmp) / "none.log")}
        LC.save(LC.record_path(w.repo, "demo"), dict(rec, run=run_, pending={k: run_[k] for k in ("eta", "left", "why", "tries")}))
        step(w, 2)
        t.eq(started(w), 0, "an unclear start is waited for")

        log = Path(tmp) / "cut.log"
        log.write_text("half an answer, then the program stopped", encoding="utf-8")
        for error, want in (("the quota is used up", False), ("", True)):
            w = _world(tmp, "restart-%d" % want)
            Path(str(log) + ".err").write_text(error, encoding="utf-8")
            rec = {"run": dict(run_, pid=999999, born=1.0, log=str(log))}
            w.d.late._finish("demo", rec, C.NOW)
            t.eq(bool(rec.get("answer")), want, "AI Watch started again, challenger ended with error text %r" % error)

        # an error in the challenge never stops the dispatch
        w = _world(tmp, "error")

        def broken(*_):
            raise ValueError("bad record")
        w.d.late.step = broken
        w.d.auto_dispatch(C.NOW)
        t.ok(any(e.startswith("LATE_CHALLENGE_ERROR") for e in w.events), "a broken challenge is an event, not a crash", repr(w.events))
