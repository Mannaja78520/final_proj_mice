"""Lease-aware AI watcher: cheap pings, fallback reassign, return after reset, unclear status check, origin-verified done.

User 2026-12-02: make ai_watch the single config-driven dispatcher on top of
tools/handoff_lease.py (PR #309). This check runs with fakes for clock, Popen,
git, and live session detection, asserting on the exact command lines that
reached Popen:
- PING: runs each registered AI's cheap-tier ping command, parses usage-limit
  reset times via ResetClock, logs to .local/ai_watch/ping.log, and flips
  available when the reset passes and ping succeeds.
- REASSIGN: when a task's owner AI is unavailable, claims via create-exclusive
  lock + git push (a refused push retains local evidence; a held lock backs
  off), writes Owner/Conversation + board, and dispatches the next available
  AI from fallback_order with a short prompt pointing at the task file.
- RETURN: when the original AI is back, waits until no live lease exists, then
  claims, pushes, and dispatches the original AI.
- UNCLEAR: a stale heartbeat uses only an injected read-only status probe;
  no chat is resumed and the live owner's task file is not changed.
- DONE: trusted only when Last commit is on origin (handoff_lease.on_origin),
  never on a self-reported Status: done alone.
"""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "AI watcher leases: cheap ping, fallback reassign, return after reset, unclear ask, origin-verified done"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))

BKK = dt.timezone(dt.timedelta(hours=7))


class FakeProc:
    def __init__(self, rc=0, out="", err=""):
        self.returncode = rc
        self._out = out
        self._err = err

    def communicate(self, timeout=None):
        return self._out, self._err

    def kill(self):
        pass


class FakeClock:
    def __init__(self, start):
        self.t = start

    def __call__(self):
        return self.t

    def advance(self, **kw):
        self.t = self.t + dt.timedelta(**kw)
        return self.t


def _task_text(owner="", conv="", lease="", status="doing", updated="2026-12-02 10:00 +0700",
               branch="claude/demo", last_commit="aaaa1111"):
    return (
        "# demo — test task\n\n"
        f"Owner: {owner}\n"
        f"Conversation: {conv}\n"
        f"Lease-until: {lease}\n"
        f"Status: {status}\n"
        f"Updated: {updated}\n"
        f"Branch: {branch}\n"
        f"Last commit: {last_commit}\n\n"
        "## Next\n"
        "1. finish feature\n"
    )


def _load_agents_cfg():
    return json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))


def _make_git(origin_shas, push_ok_box):
    calls = []

    def git(*args):
        calls.append(args)
        if args[:2] == ("merge-base", "--is-ancestor"):
            sha = args[2]
            return (0, "", "") if sha in origin_shas else (1, "", "")
        if args and args[0] == "push":
            return (0, "", "") if push_ok_box[0] else (1, "", "rejected")
        return (0, "", "")

    return git, calls


def _check_ping(t, reg, ResetClock):
    from limitwatch.pinger import AgentPinger

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        clk = FakeClock(dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK))
        state = {}
        events = []
        seen_argvs = []
        responses = {
            "claude": (0, "You've hit your limit · resets 11:00am (Asia/Bangkok)"),
            "codex": (0, "ok"),
            "gemini": (1, "RESOURCE_EXHAUSTED retry in 30m"),
        }

        def popen(argv, **kw):
            seen_argvs.append(list(argv))
            exe = argv[0]
            aid = "gemini" if exe == "agy" else exe
            rc, out = responses[aid]
            return FakeProc(rc=rc, out=out)

        pinger = AgentPinger(reg, ResetClock({"default_timezone": "+07:00"}), tmp, state, now=clk, popen_fn=popen, event_fn=events.append)
        pinger.tick()

        t.ok(len(seen_argvs) == 3, "pinger calls all 3 registered AIs on first tick", repr(seen_argvs))
        by_cli = {a[0]: a for a in seen_argvs}
        t.ok("haiku" in by_cli["claude"] and by_cli["claude"][-1] == "ok",
             "claude ping uses cheap model haiku and tiny prompt", repr(by_cli.get("claude")))
        t.ok("gpt-6-luna" in by_cli["codex"] and "model_reasoning_effort=low" in by_cli["codex"],
             "codex ping uses cheap model and low effort", repr(by_cli.get("codex")))
        t.ok("gemini-4-hydrogen-low" in by_cli["agy"] and "low" in by_cli["agy"],
             "gemini ping uses cheap model and low effort", repr(by_cli.get("agy")))

        t.ok(not pinger.is_available("claude") and pinger.is_available("codex") and not pinger.is_available("gemini"),
             "ping marks limited AIs unavailable and ok AI available", repr(state["availability"]))
        log_text = (tmp / ".local" / "ai_watch" / "ping.log").read_text(encoding="utf-8")
        t.ok("claude status=unavailable" in log_text and "codex status=available" in log_text,
             "ping results written to .local/ai_watch/ping.log", log_text)

        # Within interval: no duplicate pings
        seen_argvs.clear()
        clk.advance(minutes=2)
        pinger.tick()
        t.ok(len(seen_argvs) == 0, "no re-ping before ping_interval_seconds", repr(seen_argvs))

        # After reset passes: claude is re-pinged and becomes available
        responses["claude"] = (0, "ok")
        responses["gemini"] = (0, "ok")
        clk.advance(minutes=60)
        pinger.tick()
        t.ok(pinger.is_available("claude") and pinger.is_available("gemini"),
             "after reset passes and ping succeeds, AIs flip back to available", repr(state["availability"]))
        t.ok(any("PING BACK claude" in e for e in events), "PING BACK event recorded", repr(events))


def _check_reassign_and_return(t, reg, ResetClock):
    import handoff_lease as L
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        tasks_dir = tmp / "handoff" / "tasks"
        tasks_dir.mkdir(parents=True)
        clk = FakeClock(dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK))
        task_path = tasks_dir / "demo.md"
        task_path.write_text(
            _task_text(
                owner="claude:orig",
                conv="claude sess-1",
                lease=L.stamp(clk() + dt.timedelta(minutes=30)),
                updated=L.stamp(clk()),
            ),
            encoding="utf-8",
        )

        state = {}
        events = []
        dispatched = []
        ping_resp = {
            "claude": (1, "You've hit your limit · resets 11:00am (Asia/Bangkok)"),
            "codex": (0, "ok"),
            "gemini": (0, "ok"),
        }

        def ping_popen(argv, **kw):
            aid = "gemini" if argv[0] == "agy" else argv[0]
            rc, out = ping_resp[aid]
            return FakeProc(rc=rc, out=out)

        def disp_popen(argv, **kw):
            dispatched.append(list(argv))
            return FakeProc(rc=0, out="started")

        origin_shas = set()
        push_ok = [False]
        git, git_calls = _make_git(origin_shas, push_ok)

        pinger = AgentPinger(reg, ResetClock({"default_timezone": "+07:00"}), tmp, state, now=clk, popen_fn=ping_popen, event_fn=events.append)
        disp = LeaseDispatcher(reg, pinger, tmp, state, now=clk, popen_fn=disp_popen, git_fn=git,
                               session_alive_fn=lambda cid: False, event_fn=events.append,
                               reserve_conversation_fn=lambda aid, task: aid + " test-conversation-id",
                               launch_reserved_fn=lambda aid, name, cid, prompt, cwd, mode: dispatched.append([aid, cid, mode, prompt]),
                               branch_verified_fn=lambda root, branch: True,
                               status_probe_fn=lambda aid, cid, name: "idle")

        # A limited provider does not cancel another owner's live lease.
        pinger.tick()
        actions = disp.tick()
        t.ok(actions == [] and not dispatched and "Owner: claude:orig" in task_path.read_text(encoding="utf-8"),
             "limited owner keeps its live lease", repr((actions, dispatched)))
        text = task_path.read_text(encoding="utf-8")
        task_path.write_text(L.set_field(text, "Lease-until", L.stamp(clk() - dt.timedelta(minutes=1))), encoding="utf-8")

        # A missing ID-bound launcher or wrong branch must not reserve or claim.
        launcher = disp.launch_reserved_fn
        disp.launch_reserved_fn = None
        before_calls = len(git_calls)
        t.ok(disp.tick() == [] and len(git_calls) == before_calls and not dispatched,
             "missing reserved-ID launcher prevents claim and dispatch", repr(events[-2:]))
        disp.launch_reserved_fn = launcher
        disp.branch_verified_fn = lambda root, branch: False
        t.ok(disp.tick() == [] and len(git_calls) == before_calls and not dispatched,
             "unverified worktree branch prevents claim and dispatch", repr(events[-2:]))
        disp.branch_verified_fn = lambda root, branch: True

        # 1. Refused push retains local evidence, never resets, and does not dispatch.
        original = task_path.read_text(encoding="utf-8")
        actions = disp.tick()
        t.ok(actions == [] and not dispatched and "Owner: codex:ai-watch" in task_path.read_text(encoding="utf-8")
             and not any(call and call[0] == "reset" for call in git_calls),
             "refused push retains local claim and never dispatches or resets",
             repr((actions, dispatched, events[-2:])))
        task_path.write_text(original, encoding="utf-8")  # restore this fake fixture only

        # 2. Held create-exclusive lock must back off
        push_ok[0] = True
        lock = tmp / ".local" / "handoff_locks" / "demo.lock"
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text("busy", encoding="utf-8")
        actions = disp.tick()
        t.ok(actions == [] and not dispatched, "held create-exclusive lock backs off", repr((actions, dispatched)))
        lock.unlink()

        # 3. Normal reassign: claude limited -> codex claimed, pushed, dispatched via codex_dispatch.py
        actions = disp.tick()
        body = task_path.read_text(encoding="utf-8")
        t.ok(actions == [("reassign", "demo")], "limited owner triggers reassign", repr(actions))
        t.ok("Owner: codex:ai-watch" in body and "Conversation: codex test-conversation-id" in body,
             "reassign writes new Owner and Conversation to task file", body[:300])
        t.ok(len(dispatched) == 1 and dispatched[0][0] == "codex" and dispatched[0][1] == "codex test-conversation-id",
             "codex fake launcher receives the reserved conversation ID", repr(dispatched))
        t.ok("handoff/tasks/demo.md" in dispatched[0][-1] and len(dispatched[0][-1]) < 300,
             "reassign prompt is short and points at the task file", repr(dispatched[0][-1]))
        board_text = (tmp / ".local" / "handoff_board.md").read_text(encoding="utf-8")
        t.ok("WORKING | demo | codex:ai-watch" in board_text,
             "board updated with new WORKING owner", board_text)

        # 4. Return blocked while codex holds a LIVE lease
        dispatched.clear()
        ping_resp["claude"] = (0, "ok")
        clk.advance(minutes=30)  # 10:30: codex lease until 10:45 is still live
        state["availability"]["claude"]["unavailable_until"] = (clk() - dt.timedelta(minutes=1)).isoformat()
        state["limited"]["claude"] = state["availability"]["claude"]["unavailable_until"]
        pinger.tick()
        t.ok(pinger.is_available("claude"), "claude is back after ping ok", repr(state["availability"]["claude"]))
        actions = disp.tick()
        t.ok(actions == [] and not dispatched and "Owner: codex:ai-watch" in task_path.read_text(encoding="utf-8")
             and not any("BACKOFF RETURN" in e for e in events),
             "never return task (or attempt claim) while fallback AI holds a live lease",
             repr((actions, dispatched, events[-2:])))

        # 5. Expiry alone is not evidence that the fallback conversation stopped.
        clk.advance(minutes=20)  # 10:50: codex lease (10:45) has expired
        disp.status_probe_fn = lambda aid, cid, name: "active" if aid == "codex" else "idle"
        t.ok(disp.tick() == [] and not dispatched and "Owner: codex:ai-watch" in task_path.read_text(encoding="utf-8"),
             "expired fallback lease with active conversation still blocks return", repr(dispatched))
        disp.status_probe_fn = lambda aid, cid, name: "idle"
        actions = disp.tick()
        body = task_path.read_text(encoding="utf-8")
        t.ok(actions == [("return", "demo")] and "Owner: claude:orig" in body,
             "after fallback lease expires, task returns to original AI", repr((actions, body[:220])))
        t.ok(len(dispatched) == 1 and dispatched[0][0] == "claude" and dispatched[0][1] == "claude sess-1"
             and dispatched[0][2] == "return" and "handoff/tasks/demo.md" in dispatched[0][-1],
             "return uses original verified-idle conversation and task", repr(dispatched))

        # 6. Fallback chain: if both claude and codex are unavailable, dispatch gemini via gemini_dispatch.py
        dispatched.clear()
        ping_resp["claude"] = (1, "usage limit reached")
        ping_resp["codex"] = (1, "usage_limit_exceeded")
        clk.advance(minutes=50)  # let the returned Claude lease expire
        pinger.tick()
        actions = disp.tick()
        t.ok(actions == [("reassign", "demo")] and len(dispatched) == 1
             and dispatched[0][0] == "gemini" and dispatched[0][1] == "gemini test-conversation-id",
             "when claude and codex are unavailable, fake Gemini launcher receives reserved ID",
             repr((actions, dispatched)))


def _check_unclear_and_done(t, reg, ResetClock):
    import handoff_lease as L
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        tasks_dir = tmp / "handoff" / "tasks"
        tasks_dir.mkdir(parents=True)
        clk = FakeClock(dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK))

        # Task with stale Updated (25 min old) and live conversation
        stale_path = tasks_dir / "stale.md"
        stale_path.write_text(
            _task_text(
                owner="codex:1202",
                conv="codex 019a-live",
                lease=L.stamp(clk() + dt.timedelta(minutes=20)),
                updated=L.stamp(clk() - dt.timedelta(minutes=25)),
            ),
            encoding="utf-8",
        )
        # Task claiming Status: done whose Last commit is NOT on origin yet
        fake_done_path = tasks_dir / "fakedone.md"
        fake_done_path.write_text(
            _task_text(
                owner="",
                status="done",
                updated=L.stamp(clk()),
                last_commit="deadbeef",
            ),
            encoding="utf-8",
        )

        state = {}
        asked_argvs = []
        origin_shas = set()
        git, _ = _make_git(origin_shas, [True])

        def ok_ping(argv, **kw):
            return FakeProc(rc=0, out="ok")

        def status_probe(agent, conversation, name):
            asked_argvs.append((agent, conversation, name))
            return "Running QC step 2, no blocker, commit pushed."

        alive = {"019a-live"}
        pinger = AgentPinger(reg, ResetClock({"default_timezone": "+07:00"}), tmp, state, now=clk, popen_fn=ok_ping)
        disp = LeaseDispatcher(reg, pinger, tmp, state, now=clk, git_fn=git,
                               session_alive_fn=lambda cid: cid in alive, status_probe_fn=status_probe)

        original = stale_path.read_text(encoding="utf-8")
        pinger.tick()
        actions = disp.tick()

        # UNCLEAR check uses a read-only probe without resuming a chat.
        t.ok(("unclear", "stale") in actions and asked_argvs == [("codex", "019a-live", "stale")],
             "stale heartbeat uses exact conversation in read-only probe", repr((actions, asked_argvs)))
        stale_text = stale_path.read_text(encoding="utf-8")
        t.ok(stale_text == original, "read-only status probe does not edit the owner's task", stale_text)

        # Cooldown prevents immediate re-ask
        asked_argvs.clear()
        clk.advance(minutes=5)
        disp.tick()
        t.ok(len(asked_argvs) == 0, "unclear status check respects cooldown", repr(asked_argvs))

        # DONE verification: not on origin -> UNFINISHED on board, is_done False
        t.ok(not disp.is_done(L.Task("fakedone", fake_done_path.read_text(encoding="utf-8"))),
             "self-reported done without commit on origin is NOT done", "")
        board_before = (tmp / ".local" / "handoff_board.md").read_text(encoding="utf-8")
        t.ok("UNFINISHED | fakedone" in board_before and "DONE | fakedone" not in board_before,
             "board shows UNFINISHED when done commit is not on origin", board_before)

        # Once commit reaches origin -> DONE
        origin_shas.add("deadbeef")
        disp.tick()
        t.ok(disp.is_done(L.Task("fakedone", fake_done_path.read_text(encoding="utf-8"))),
             "done with commit on origin is verified DONE", "")
        board_after = (tmp / ".local" / "handoff_board.md").read_text(encoding="utf-8")
        t.ok("DONE | fakedone" in board_after, "board shows DONE once commit is on origin", board_after)


def _check_scoped_handoff(t):
    from types import SimpleNamespace
    from unittest.mock import patch
    import handoff_lease as L
    import limitwatch.watcher as W
    from limitwatch.lease_dispatch import LeaseDispatcher
    now = dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK)
    class Registry:
        lease_minutes = 45
        def resolve(self, owner):
            return owner.split(":", 1)[0]
        def fallback_candidates(self, exclude):
            return [x for x in ("codex", "gemini") if x not in exclude]
        def prompt(self, kind, **kwargs):
            return kind
    class Pinger:
        available = {"codex": False, "gemini": True}
        def is_available(self, name, now):
            return self.available[name]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d)
        task = root / "handoff" / "tasks" / "demo.md"
        task.parent.mkdir(parents=True)
        task.write_text(_task_text(owner="codex:original", conv="codex old-id", branch="task/demo",
                                   lease=L.stamp(now - dt.timedelta(minutes=10))), encoding="utf-8")
        source = root / "source.jsonl"
        source.write_text("limit", encoding="utf-8")
        guard = W.brief.capture_source_guard(str(source), 5)
        item = {"repo": str(root), "task_file": str(task), "session": "old-id", "provider": "codex",
                "guard": guard, "owner": "codex:original", "conversation": "codex old-id",
                "branch": "task/demo", "status": "pending", "dispatcher_state": {}}
        statuses = {"codex": "active", "gemini": "idle"}
        calls, registry, pinger = [], Registry(), Pinger()
        w = object.__new__(W.Watcher)
        w.repo_root, w.registry, w.pinger = str(root), registry, pinger
        w.dispatcher = SimpleNamespace(handoff_tracker_fn=lambda item, action: action())
        w.state, w.event = {"pending_handoffs": {"one": item}}, lambda message: None
        w._scoped_dispatcher = lambda repo, state, guard: LeaseDispatcher(
            registry, pinger, repo, state, git_fn=lambda *args: (0, "", ""),
            reserve_conversation_fn=lambda *args: "gemini new-id",
            launch_reserved_fn=lambda aid, name, cid, prompt, cwd, mode: calls.append((aid, cid, mode, cwd)),
            branch_verified_fn=lambda *args: True, status_probe_fn=lambda aid, cid, name: statuses[aid])
        with patch.object(W.brief, "session_task", return_value=(str(root), str(task))):
            w.dispatcher.handoff_tracker_fn = None
            w._dispatch_pending(now)
            t.ok(not calls and item["status"] == "pending", "missing lifecycle tracker blocks handoff", repr(calls))
            w.dispatcher.handoff_tracker_fn = lambda item, action: action()
            w._dispatch_pending(now)
            t.ok(not calls, "active original conversation blocks scoped handoff", repr(calls))
            statuses["codex"] = "idle"
            w._dispatch_pending(now)
            t.ok(calls == [("gemini", "gemini new-id", "reassign", str(root))],
                 "scoped handoff uses exact reserved ID and worktree", repr(calls))
            pinger.available["codex"] = True
            w._dispatch_pending(now + dt.timedelta(minutes=10))
            t.ok(len(calls) == 1, "live fallback lease blocks return", repr(calls))
            statuses["gemini"] = "active"
            w._dispatch_pending(now + dt.timedelta(minutes=46))
            t.ok(len(calls) == 1, "active fallback blocks return after lease expiry", repr(calls))
            statuses["gemini"] = "idle"
            w._dispatch_pending(now + dt.timedelta(minutes=46))
            t.ok(calls[-1] == ("codex", "codex old-id", "return", str(root)) and item["status"] == "returned",
                 "verified-idle return uses original conversation and worktree", repr(calls))


def _check_handoff_source_race(t):
    from types import SimpleNamespace
    from unittest.mock import patch
    import handoff_lease as L
    import limitwatch.watcher as W
    from limitwatch.lease_dispatch import LeaseDispatcher
    now = dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK)
    class Registry:
        lease_minutes = 45
        def resolve(self, owner):
            return owner.split(":", 1)[0]
        def fallback_candidates(self, exclude):
            return ["gemini"]
        def prompt(self, kind, **kwargs):
            return kind
    class Pinger:
        def is_available(self, name, now):
            return name == "gemini"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d)
        path = root / "handoff" / "tasks" / "demo.md"
        path.parent.mkdir(parents=True)
        path.write_text(_task_text(owner="codex:old", conv="codex old-id", branch="task/demo",
                                   lease=L.stamp(now - dt.timedelta(minutes=10))), encoding="utf-8")
        source = root / "source.jsonl"
        source.write_text("limit", encoding="utf-8")
        guard = W.brief.capture_source_guard(str(source), 5)
        item = {"repo": str(root), "task_file": str(path), "session": "old-id", "provider": "codex",
                "guard": guard, "owner": "codex:old", "conversation": "codex old-id",
                "branch": "task/demo", "status": "pending", "dispatcher_state": {}}
        calls = []
        def reserve(*args):
            source.write_text("limit changed", encoding="utf-8")
            return "gemini new-id"
        w = object.__new__(W.Watcher)
        w.repo_root, w.registry, w.pinger = str(root), Registry(), Pinger()
        w.state, w.event, w.now = {"pending_handoffs": {"one": item}}, lambda message: None, lambda: now
        w.dispatcher = SimpleNamespace(reserve_conversation_fn=reserve,
            launch_reserved_fn=lambda *args: calls.append(args), status_probe_fn=lambda *args: "idle",
            branch_verified_fn=lambda *args: True, handoff_tracker_fn=lambda item, action: action())
        def fake_dispatcher(*args, **kwargs):
            return LeaseDispatcher(*args, git_fn=lambda *a: (0, "", ""), **kwargs)
        with patch.object(W.brief, "session_task", return_value=(str(root), str(path))), \
             patch.object(W, "LeaseDispatcher", side_effect=fake_dispatcher):
            w._dispatch_pending(now)
        rec = item["dispatcher_state"].get("reassigned", {}).get("demo", {})
        t.ok(not calls and rec.get("launch_error") == "original transcript changed during claim",
             "source change during handoff prevents launch and retains lease", repr((calls, rec)))


def _check_activity_lock(t):
    from limitwatch.watcher import Watcher
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d)
        path = root / ".local" / "ai_active.lock"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"tool": "gemini", "watcher_instance": "other"}), encoding="utf-8")
        before = path.read_bytes()
        w = object.__new__(Watcher)
        w.repo_root, w.cfg, w._lock_owner = str(root), {"active_lock": ".local/ai_active.lock"}, "ours"
        w.state = {"jobs": []}
        w.now = lambda: dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK)
        job = {"provider": "codex"}
        blocked = w._editing_other(job) == "gemini" and not w._acquire_activity(job)
        w._lock_sync()
        t.ok(blocked and path.read_bytes() == before, "foreign activity lock blocks and is preserved", "")
        path.unlink()  # only this temporary test fixture
        acquired = w._acquire_activity(job)
        w._lock_sync()
        t.ok(acquired and not path.exists(), "own temporary activity lock can be released", "")
        job["status"] = "launching"
        w.state = {"jobs": [job]}
        w._lock_sync()
        w._check_running(w.now())
        t.ok(path.exists() and w._editing_other({"provider": "gemini"}) == "codex"
             and job["status"] == "launching",
             "unknown spawn outcome keeps the activity lock and blocks another worker", repr(w.state))


def _check_stale_running_jobs(t):
    from limitwatch.watcher import Watcher
    class Launcher:
        def running(self, job):
            return False, {"unknown": None, "failed": 1, "done": 0}[job["id"]]
    w = object.__new__(Watcher)
    w.state = {"jobs": [{"id": key, "status": "running", "provider": "codex", "goal": "g"}
                        for key in ("unknown", "failed", "done")]}
    w.providers = {"codex": {}}
    w.launcher, w.event = Launcher(), lambda msg: None
    rounds = []
    w._next_round = lambda job, now: rounds.append(job["id"])
    w._lock_sync = lambda: None
    w._check_running(dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK))
    states = [job["status"] for job in w.state["jobs"]]
    t.ok(states == ["unknown", "failed", "done"] and rounds == ["done"],
         "vanished or failed worker never counts as success or starts next round", repr((states, rounds)))


def _check_worktree_task_lookup(t):
    from types import SimpleNamespace
    from unittest.mock import patch
    from limitwatch import brief
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d)
        first, second = root / "first", root / "second"
        for folder in (first, second):
            (folder / "handoff" / "tasks").mkdir(parents=True)
        source = root / "rollout.txt"
        source.write_text("handoff/tasks/demo.md", encoding="utf-8")
        def write(folder, branch):
            (folder / "handoff" / "tasks" / "demo.md").write_text(
                _task_text(owner="codex:test", conv="codex exact-id", branch=branch), encoding="utf-8")
        write(first, "task/one")
        def git(argv, **kwargs):
            folder = Path(argv[2])
            if argv[3:5] == ["worktree", "list"]:
                return SimpleNamespace(stdout="worktree %s\nworktree %s\n" % (first, second))
            return SimpleNamespace(stdout=("task/one" if folder == first else "task/two") + "\n")
        with patch.object(brief.subprocess, "run", side_effect=git):
            found = brief.session_task(str(root), "exact-id", "codex", str(source))
            t.ok(found is not None and Path(found[0]) == first,
                 "exact conversation and branch identify the worktree", repr(found))
            write(second, "task/two")
            t.ok(brief.session_task(str(root), "exact-id", "codex", str(source)) is None,
                 "ambiguous matching worktrees fail closed", "")
            t.ok(brief.session_task(str(root), "other-id", "codex", str(source)) is None,
                 "unknown conversation finds no task", "")
        guard = brief.capture_source_guard(str(source), source.stat().st_size)
        t.ok(brief.source_unchanged(guard), "unchanged source accepted", repr(guard))
        with source.open("ab") as f:
            f.write(b"x")
        t.ok(not brief.source_unchanged(guard), "one-byte transcript growth prevents resume", "")
        source.unlink()
        t.ok(not brief.source_unchanged(guard), "missing transcript prevents resume", "")


def _check_claim_race(t, reg):
    from unittest.mock import patch
    import handoff_lease as L
    import limitwatch.lease_dispatch as D
    now = dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tasks = Path(d) / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        path = tasks / "race.md"
        path.write_text(_task_text(owner="codex:original", lease=L.stamp(now - dt.timedelta(minutes=2))), encoding="utf-8")
        calls = []
        original_open = D.os.open
        def acquire(*args, **kwargs):
            fd = original_open(*args, **kwargs)
            path.write_text(_task_text(owner="codex:original", lease=L.stamp(now + dt.timedelta(minutes=20))), encoding="utf-8")
            return fd
        disp = D.LeaseDispatcher(reg, None, d, {}, git_fn=lambda *a: (calls.append(a) or (0, "", "")))
        with patch.object(D.os, "open", side_effect=acquire):
            ok, reason = disp._claim_and_push(path, "gemini:other", "simulated-id", now)
        t.ok(not ok and "live lease" in reason and not calls,
             "claim rereads lease under lock and refuses a newly live owner", repr((ok, reason, calls)))
        old = _task_text(owner="codex:original", conv="codex old-id", branch="task/demo",
                         lease=L.stamp(now - dt.timedelta(minutes=2)))
        path.write_text(old, encoding="utf-8")
        def swap_conversation(*args, **kwargs):
            fd = original_open(*args, **kwargs)
            path.write_text(old.replace("codex old-id", "codex new-id"), encoding="utf-8")
            return fd
        with patch.object(D.os, "open", side_effect=swap_conversation):
            ok, reason = disp._claim_and_push(path, "codex:original", "codex old-id", now,
                                              expected_owner="codex:original",
                                              expected_conversation="codex old-id", expected_branch="task/demo")
        t.ok(not ok and "identity" in reason and not calls,
             "conversation changed under lock prevents claim", repr((ok, reason, calls)))


def _check_queued_resume_guards(t):
    from unittest.mock import patch
    import handoff_lease as L
    import limitwatch.watcher as W
    now = dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d)
        task = root / "demo.md"
        def save(minutes):
            task.write_text(_task_text(owner="codex:one", conv="codex example", branch="task/demo",
                                       lease=L.stamp(now + dt.timedelta(minutes=minutes))), encoding="utf-8")
        transcript = root / "source.jsonl"
        transcript.write_text("event", encoding="utf-8")
        def job(name, bound=True):
            row = {"id": name, "status": "pending", "due": (now - dt.timedelta(seconds=1)).isoformat(),
                   "kind": "resume", "provider": "codex", "session": "example",
                   "guard": W.brief.capture_source_guard(str(transcript), 5)}
            if bound:
                row["task_file"] = str(task)
            return row
        class Launcher:
            def __init__(self):
                self.calls = []
            def start(self, row):
                saved_job = next(x for x in json.loads((root / "state.json").read_text(encoding="utf-8"))["jobs"]
                                 if x["id"] == row["id"])
                t.ok(saved_job["status"] == "launching", "launch intent is persisted before a worker starts", repr(saved_job))
                self.calls.append(row["id"])
                row.update(pid=0, log="fake")
        w = object.__new__(W.Watcher)
        w.repo_root, w.out, w.launcher = str(root), root, Launcher()
        w.state_path = root / "state.json"
        w.event = lambda text: None
        w._editing_other = lambda row: None
        w._lock_sync = lambda: None
        w._acquire_activity = lambda job: True
        w._claim_resume = lambda *args: (True, "fake published lease")
        with patch.object(W.brief, "session_task", return_value=(str(root), str(task))), \
             patch.object(W.brief, "remote_head_matches", return_value=True), \
             patch.object(W, "session_running", return_value=False):
            old, live = job("old", False), job("live")
            save(10)
            w.state = {"jobs": [old, live]}
            w._fire_due(now)
            t.ok(old["status"] == "skipped" and live["status"] == "pending" and not w.launcher.calls,
                 "old unbound resume is skipped and live lease waits", repr(w.state))
            save(-10)
            desktop, ready = job("desktop"), job("ready")
            with patch.object(W.brief, "resumable_cli_source", return_value=False):
                w.state = {"jobs": [desktop]}
                w._fire_due(now)
            t.ok(desktop["status"] == "pending" and not w.launcher.calls,
                 "desktop or unknown session waits when activity cannot be verified", repr(desktop))
            with patch.object(W.brief, "resumable_cli_source", return_value=True):
                failed_claim = job("failed-claim")
                w.state = {"jobs": [failed_claim]}
                w._claim_resume = lambda *args: (False, "push refused")
                w._fire_due(now)
                t.ok(failed_claim["status"] == "pending" and not w.launcher.calls,
                     "refused lease publication never launches", repr(failed_claim))
                w.state = {"jobs": [ready]}
                w._claim_resume = lambda *args: (True, "fake published lease")
                w._fire_due(now)
            t.ok(ready["status"] == "running" and w.launcher.calls == ["ready"],
                 "verified eligible CLI resume reaches only fake launcher", repr(ready))
            w.launcher.calls.clear()
            log = root / "rollout.jsonl"
            log.write_text("event", encoding="utf-8")
            raced = job("raced")
            raced["guard"] = W.brief.capture_source_guard(str(log), 5)
            def claim_and_resume(*args):
                log.write_text("event" + "x" * 100, encoding="utf-8")
                return True, "fake published lease"
            with patch.object(W.brief, "resumable_cli_source", return_value=True):
                w._claim_resume = claim_and_resume
                w.state = {"jobs": [raced]}
                w._fire_due(now)
            t.ok(raced["status"] == "skipped" and not w.launcher.calls,
                 "conversation resumed during claim is never launched again", repr(raced))


def run(t):
    from limitwatch.agents import AgentRegistry
    from limitwatch.reset_time import ResetClock

    reg = AgentRegistry(_load_agents_cfg())
    _check_ping(t, reg, ResetClock)
    _check_reassign_and_return(t, reg, ResetClock)
    _check_unclear_and_done(t, reg, ResetClock)
    _check_queued_resume_guards(t)
    _check_claim_race(t, reg)
    _check_worktree_task_lookup(t)
    _check_stale_running_jobs(t)
    _check_activity_lock(t)
    _check_scoped_handoff(t)
    _check_handoff_source_race(t)
