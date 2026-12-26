"""Lease-aware AI watcher: cheap pings, fallback reassign, return after reset, unclear status check, origin-verified done.

User 2026-12-02: make ai_watch the single config-driven dispatcher on top of
tools/handoff_lease.py (PR #309). This check runs with fakes for clock, Popen,
git, and live session detection, asserting on the exact command lines that
reached Popen:
- PING: runs each registered AI's cheap-tier ping command, parses usage-limit
  reset times via ResetClock, logs to .local/ai_watch/ping.log, and flips
  available when the reset passes and ping succeeds.
- REASSIGN: when a task's owner AI is unavailable, claims via create-exclusive
  lock + git push (refused push or held lock backs off and restores the task
  file), writes Owner/Conversation + board, and dispatches the next available
  AI from fallback_order with a short prompt pointing at the task file.
- RETURN: when the original AI is back, waits until no live lease exists, then
  claims, pushes, and dispatches the original AI.
- UNCLEAR: stale Updated heartbeat with a live conversation asks one short
  status question inside the SAME conversation at cheapest effort and writes
  the answer into the task file.
- DONE: trusted only when Last commit is on origin (handoff_lease.on_origin),
  never on a self-reported Status: done alone.
"""
import copy
import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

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
        f"Status: {status}\nTier: normal\n"
        f"Updated: {updated}\n"
        f"Branch: {branch}\n"
        f"Last commit: {last_commit}\n\n"
        "## Goal\nFinish the demo feature so the lease flow can be followed end to end.\n\n"
        "## Doing now\n1. Finish the feature in tools/demo.py.\nChecked by: qc/checks/check_demo.py\n\n"
        "## Next\n"
        "1. finish feature\n"
    )


def _load_agents_cfg():
    return F.agents_any_work()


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
    from limitwatch.pinger import AgentPinger, mark_limit

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        clk = FakeClock(dt.datetime(2026, 12, 2, 10, 0, tzinfo=BKK))
        state = {}
        events = []
        seen_argvs = []
        seen_cwds = {}
        responses = {
            "claude": (0, "You've hit your limit · resets 11:00am (Asia/Bangkok)"),
            "codex": (0, "ok"),
            "gemini": (1, "RESOURCE_EXHAUSTED retry in 30m"),
            "claude_agy": (0, "ok"),
        }

        def _aid_for(argv):
            if argv[0] == "agy":
                return "claude_agy" if any("claude-" in part for part in argv) else "gemini"
            return argv[0]

        def popen(argv, **kw):
            seen_argvs.append(list(argv))
            seen_cwds[_aid_for(argv)] = (Path(kw["cwd"]), list(Path(kw["cwd"]).iterdir()))
            rc, out = responses[_aid_for(argv)]
            return FakeProc(rc=rc, out=out)

        pinger = AgentPinger(reg, ResetClock({"default_timezone": "+07:00"}), tmp, state, now=clk, popen_fn=popen, event_fn=events.append)
        pinger.tick()

        t.ok(len(seen_argvs) == len(reg.ids()), "pinger calls all %d registered AIs on first tick" % len(reg.ids()), repr(seen_argvs))
        by_aid = {_aid_for(a): a for a in seen_argvs}
        t.ok("haiku" in by_aid["claude"] and by_aid["claude"][-1] == "ok",
             "claude ping uses cheap model haiku and tiny prompt", repr(by_aid.get("claude")))
        lean = {"--safe-mode", "--strict-mcp-config", "--no-session-persistence", "--system-prompt", "--tools"}
        c = by_aid["claude"]
        t.ok(lean <= set(c) and c[c.index("--tools") + 1] == "",
             "claude ping loads no rules, memory, connectors or tools", repr(c))
        t.ok("gpt-6-luna" in by_aid["codex"] and "model_reasoning_effort=low" in by_aid["codex"],
             "codex ping uses cheap model and low effort", repr(by_aid.get("codex")))
        t.ok(seen_cwds["codex"][0] != tmp and not seen_cwds["codex"][1] and not seen_cwds["codex"][0].exists(),
             "codex ping uses and cleans an empty isolated folder", repr(seen_cwds["codex"]))
        t.ok(all(seen_cwds[a][0] == tmp for a in ("claude", "gemini", "claude_agy")),
             "other agents retain the repo working folder", repr(seen_cwds))
        t.ok({"--ignore-user-config", "--ignore-rules", "--sandbox", "read-only"} <= set(by_aid["codex"]),
             "codex ping ignores rules and user config", repr(by_aid["codex"]))
        with patch("limitwatch.pinger.tempfile.TemporaryDirectory", side_effect=OSError("scratch unavailable")):
            error_state = {}
            AgentPinger(reg, ResetClock({}), tmp, error_state, now=clk, popen_fn=popen).tick()
        t.ok(error_state["availability"]["codex"]["status"] == "unknown"
             and "gemini" in error_state["availability"],
             "scratch failure is unknown and other pings continue", repr(error_state))
        responses["codex"] = (1, "usage_limit_exceeded")
        limited = pinger.ping("codex")
        t.ok(limited["status"] == "unavailable" and "codex" in state["limited"],
             "isolated codex ping still detects usage limits", repr(limited))
        responses["codex"] = (0, "ok")
        pinger.ping("codex")
        t.ok("gemini-helium-low" in by_aid["gemini"] and "low" in by_aid["gemini"],
             "gemini ping uses cheap model and low effort", repr(by_aid.get("gemini")))
        t.ok("claude-sonnet-5-5-low" in by_aid["claude_agy"] and "low" in by_aid["claude_agy"],
             "claude_agy ping uses cheap sonnet model and low effort", repr(by_aid.get("claude_agy")))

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

        # Without a live reading, retry before the provider's announced reset.
        saved = copy.deepcopy(state)
        state["availability"]["claude"].update(unavailable_until="2026-12-05T02:00:00+00:00")
        clk.advance(seconds=reg.unavailable_recheck - 180)
        pinger.tick()
        t.ok(not any("haiku" in a for a in seen_argvs),
             "no ping of a limited AI before the backstop interval", repr(seen_argvs))
        clk.advance(minutes=1)
        pinger.tick()
        t.ok(any("haiku" in a for a in seen_argvs),
             "one backstop ping after unavailable_recheck_seconds (a limit can lift early)", repr(seen_argvs))
        state.clear()
        state.update(saved)          # the pinger holds this same dict
        clk.t = dt.datetime(2026, 12, 2, 10, 2, tzinfo=BKK)
        events.clear()

        # After reset passes: claude is re-pinged and becomes available
        responses["claude"] = (0, "ok")
        responses["gemini"] = (0, "ok")
        clk.advance(minutes=60)
        pinger.tick()
        t.ok(pinger.is_available("claude") and pinger.is_available("gemini"),
             "after reset passes and ping succeeds, AIs flip back to available", repr(state["availability"]))
        t.ok(any("PING BACK claude" in e for e in events), "PING BACK event recorded", repr(events))

        from limitwatch.quota import AgentQuota, QuotaBucket
        future = clk() + dt.timedelta(hours=12)
        wstate = {"limited": {"claude": future.isoformat()}, "limit_observed_at": {"claude": clk().isoformat()}}
        clk.advance(minutes=1)
        checked = AgentPinger(reg, ResetClock({}), tmp, wstate, now=clk, popen_fn=popen,
                              quota_fn=lambda aid, now: AgentQuota(aid, "ok", [QuotaBucket("week", 70, future)],
                                                                   observed_at=now, live=True))
        seen_argvs.clear()
        checked.tick()
        t.ok(not any("haiku" in argv for argv in seen_argvs) and checked.is_available("claude")
             and wstate["availability"]["claude"]["status"] == "available"
             and "claude" not in wstate["limited"] and "claude" not in wstate["limit_observed_at"],
             "watcher tick clears both limit marks from live quota without a model ping", repr(wstate))
        mark_limit(wstate, "gemini", future, clk(), predicted=checked.quota_fn("gemini", clk()).buckets)
        mark_limit(wstate, "gemini_argon", future, clk())
        clk.advance(minutes=1)
        t.eq(checked.reconcile_quota("gemini", checked.quota_fn("gemini", clk()), clk()), False,
             "unchanged quota cannot clear a proactive burn-rate hold")
        healthy = checked.quota_fn
        checked.quota_fn = lambda aid, now: AgentQuota(aid, "ok", [QuotaBucket("week", 70, future)],
            observed_at=now, live=True, model_buckets=[QuotaBucket("week (other pool)", 0, future)])
        checked.tick()
        checked.quota_fn = healthy
        clk.advance(minutes=1)
        t.eq(checked.reconcile_quota("gemini", checked.quota_fn("gemini", clk()), clk()), False,
             "another pool hitting its limit does not discard the proactive hold")
        refilled = AgentQuota("gemini", "ok", [QuotaBucket("week", 95, future + dt.timedelta(days=7)),
                                               QuotaBucket("5h", 100)],
                              observed_at=clk(), live=True)
        t.ok(checked.reconcile_quota("gemini", refilled, clk()) and "gemini_argon" not in wstate["limited"],
             "a refilled window clears the proactive hold and mirrored alias", repr(wstate))
        mark_limit(wstate, "gemini", future, clk())
        clk.advance(minutes=1)
        refilled.observed_at = clk()
        t.eq(checked.reconcile_quota("gemini", refilled, clk()), False,
             "a limit right after apparent recovery backs off before trying again")
        clk.advance(seconds=reg.unavailable_recheck - 120)
        checked.quota_fn = lambda aid, now: AgentQuota(aid, "blocked", observed_at=now, live=True)
        checked.tick()
        checked.quota_fn = healthy
        clk.advance(seconds=61)
        refilled.observed_at = clk()
        t.eq(checked.reconcile_quota("gemini", refilled, clk()), True,
             "a newer denial cannot extend the first recovery backoff")

        mark_limit(wstate, "codex", future, clk())
        receipt = [checked.limit_snapshot("codex"), dict(wstate["availability"]["gemini"])]
        checked.quota_fn = lambda aid, now: AgentQuota(aid, "blocked", observed_at=now, live=True)
        clk.advance(minutes=1)
        checked.tick()
        checked.adopt_recovery("codex", receipt)
        t.eq(checked.is_available("codex"), False, "a fresh denial invalidates an older launch receipt")

        # an expired mark is still stored, and a later ping found the quota empty again
        mark_limit(wstate, "claude", clk() - dt.timedelta(minutes=1), clk() - dt.timedelta(minutes=10))
        old_receipt = [checked.limit_snapshot("claude"), dict(wstate["availability"]["claude"])]
        wstate["availability"]["claude"] = {"status": "unavailable", "unavailable_until": future.isoformat(),
                                            "last_ping": clk().isoformat(), "reason": "quota 0% left"}
        between = AgentQuota("claude", "ok", [QuotaBucket("week", 70, future)], live=True,
                             observed_at=clk() - dt.timedelta(minutes=5))
        t.eq(checked.reconcile_quota("claude", between, clk()), False,
             "a reading older than the newest denial cannot clear it")
        checked.adopt_recovery("claude", old_receipt)
        t.eq(checked.is_available("claude"), False, "a receipt older than the newest denial cannot clear it")

        wstate["availability"]["gemini"] = {"status": "unavailable", "reason": "program not found",
            "last_ping": clk().isoformat(), "unavailable_until": (clk() + dt.timedelta(minutes=30)).isoformat()}
        clk.advance(minutes=1)
        t.eq(checked.due("gemini", clk()), False, "a failed executable lookup is not retried every tick")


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
            "claude_agy": (0, "ok"),
        }

        def ping_popen(argv, **kw):
            if argv[0] == "agy":
                aid = "claude_agy" if any("claude-" in part for part in argv) else "gemini"
            else:
                aid = argv[0]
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
                               session_alive_fn=lambda cid: False, event_fn=events.append)

        # A limit, an expired lease, or an unknown process is not proof of exit.
        pinger.tick()
        held = L.Task("demo", task_path.read_text(encoding="utf-8"))
        t.ok(disp.tick() == [] and not dispatched,
             "quota limit does not take over an owned task", repr(events[-2:]))
        t.ok(not disp.owner_stopped(held, "claude", {}, clk() + dt.timedelta(hours=2)),
             "expired lease and quota state do not prove worker termination", "")
        ok, why = disp._claim_and_push(task_path, "codex:ai-watch", "test", clk(), force_release_limited=True)
        t.ok(not ok and "unverified" in why and not dispatched,
             "forced quota claim also fails closed without stop proof", why)

        # Exercise the existing claim/push/return paths under a simulated future
        # trusted stop-proof provider; production currently has no such provider.
        disp.owner_stopped = lambda *args: True

        # 1. Refused push must roll back task file and NOT dispatch
        pinger.tick()
        actions = disp.tick()
        t.ok(actions == [] and not dispatched and "Owner: claude:orig" in task_path.read_text(encoding="utf-8"),
             "refused git push rolls back claim and backs off without dispatching",
             repr((actions, dispatched, events[-2:])))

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
        t.ok("Owner: codex:ai-watch" in body and "Conversation: codex dispatch" in body,
             "reassign writes new Owner and Conversation to task file", body[:300])
        t.ok(len(dispatched) == 1 and any(a.endswith("tools/codex_dispatch.py") for a in dispatched[0]),
             "codex dispatch invokes tools/codex_dispatch.py", repr(dispatched))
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
        pinger.tick()
        t.ok(pinger.is_available("claude"), "claude is back after ping ok", repr(state["availability"]["claude"]))
        actions = disp.tick()
        t.ok(actions == [] and not dispatched and "Owner: codex:ai-watch" in task_path.read_text(encoding="utf-8")
             and not any("BACKOFF RETURN" in e for e in events),
             "never return task (or attempt claim) while fallback AI holds a live lease",
             repr((actions, dispatched, events[-2:])))

        # 5. Return succeeds once fallback lease expires
        clk.advance(minutes=20)  # 10:50: codex lease (10:45) has expired
        actions = disp.tick()
        body = task_path.read_text(encoding="utf-8")
        t.ok(actions == [("return", "demo")] and "Owner: claude:orig" in body,
             "after fallback lease expires, task returns to original AI", repr((actions, body[:220])))
        t.ok(len(dispatched) == 1 and dispatched[0][0] == "claude" and "handoff/tasks/demo.md" in dispatched[0][-1],
             "return dispatches original AI (claude CLI) with short prompt", repr(dispatched))
        sent = dispatched[0] if dispatched else []
        t.ok("--tools" in sent and "ToolSearch" in sent[sent.index("--tools") + 1].split(",")
             and sent.index("--tools") + 2 == sent.index("--output-format"),
             "launched Claude worker gets the limited tool list, ToolSearch kept", repr(sent))
        claude_cfg = reg.get("claude") or {}
        for sec in ("tier_dispatch", "dispatch", "fresh_dispatch"):
            argv = claude_cfg.get(sec, {}).get("argv", [])
            t.ok("--tools" in argv and argv.index("--tools") + 2 == argv.index("--output-format"),
                 "claude %s limits tools, list sits before --output-format" % sec, repr(argv))

        # 6. Fallback chain: if both claude and codex are unavailable, dispatch gemini via gemini_dispatch.py
        dispatched.clear()
        ping_resp["claude"] = (1, "usage limit reached")
        ping_resp["codex"] = (1, "usage_limit_exceeded")
        clk.advance(minutes=10)
        pinger.tick()
        actions = disp.tick()
        t.ok(actions == [("reassign", "demo")] and len(dispatched) == 1
             and any(a.endswith("tools/gemini_dispatch.py") for a in dispatched[0]),
             "when claude and codex are unavailable, reassigns to gemini via tools/gemini_dispatch.py",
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

        def ask_popen(argv, **kw):
            asked_argvs.append(list(argv))
            return FakeProc(rc=0, out="Running QC step 2, no blocker, commit pushed.")

        alive = {"019a-live"}
        pinger = AgentPinger(reg, ResetClock({"default_timezone": "+07:00"}), tmp, state, now=clk, popen_fn=ok_ping)
        disp = LeaseDispatcher(reg, pinger, tmp, state, now=clk, popen_fn=ask_popen, git_fn=git,
                               session_alive_fn=lambda cid: cid in alive)

        pinger.tick()
        actions = disp.tick()

        # UNCLEAR check
        t.ok(("unclear", "stale") in actions and len(asked_argvs) == 1,
             "stale heartbeat with alive session triggers same-conversation status ask", repr((actions, asked_argvs)))
        cmd = asked_argvs[0]
        t.ok(cmd[0] == "codex" and "resume" in cmd and "019a-live" in cmd and "gpt-6-luna" in cmd,
             "unclear ask resumes exact conversation at cheapest model", repr(cmd))
        stale_text = stale_path.read_text(encoding="utf-8")
        t.ok("## Status check" in stale_text and "Running QC step 2" in stale_text,
             "unclear answer written into task file", stale_text)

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


def _git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.stdout.strip()


def _check_safe_start(t, reg, ResetClock):
    """Merged branch/PR is done, newest copy across branches wins, unsure skips, first watcher start only records."""
    import handoff_lease as L
    import handoff_live as HL
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger
    from limitwatch.watcher import Watcher

    tmp = Path(tempfile.mkdtemp(prefix="qc_watch_safe_start_"))
    origin = tmp / "origin.git"
    repo = tmp / "repo"
    wt_stale = tmp / "wt_stale"
    try:
        now = dt.datetime.now(BKK).replace(second=0, microsecond=0)
        lapsed = L.stamp(now - dt.timedelta(hours=1))
        upd_old = L.stamp(now - dt.timedelta(minutes=30))
        upd_new = L.stamp(now - dt.timedelta(minutes=2))
        live_lease = L.stamp(now + dt.timedelta(minutes=40))

        subprocess.run(["git", "init", "--bare", str(origin)], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        subprocess.run(["git", "clone", str(origin), str(repo)], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        _git(repo, "config", "user.email", "qc@example.com")
        _git(repo, "config", "user.name", "QC")
        _git(repo, "checkout", "-b", "main")
        (repo / "handoff" / "tasks").mkdir(parents=True)
        (repo / "handoff" / "tasks" / "deleted-on-main.md").write_text(
            _task_text(owner="codex:1", lease=lapsed, updated=upd_old, branch="claude/deleted-on-main"),
            encoding="utf-8",
        )
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "init")
        _git(repo, "push", "-u", "origin", "main")

        # Stale linked worktree still holds deleted-on-main.md before it is deleted on main
        _git(repo, "checkout", "-b", "claude/stale-wt")
        _git(repo, "checkout", "main")
        _git(repo, "worktree", "add", str(wt_stale), "claude/stale-wt")
        _git(repo, "rm", "handoff/tasks/deleted-on-main.md")
        _git(repo, "commit", "-m", "delete finished task")
        _git(repo, "push", "origin", "main")

        # Branch merged via git merge --no-ff (still says Status: doing)
        _git(repo, "checkout", "-b", "claude/git-merged")
        (repo / "handoff" / "tasks").mkdir(parents=True, exist_ok=True)
        (repo / "handoff" / "tasks" / "git-merged.md").write_text(
            _task_text(owner="codex:1", lease=lapsed, updated=upd_old, branch="claude/git-merged"),
            encoding="utf-8",
        )
        _git(repo, "add", "handoff/tasks/git-merged.md")
        _git(repo, "commit", "-m", "git merged task")
        _git(repo, "push", "-u", "origin", "claude/git-merged")
        _git(repo, "checkout", "main")
        _git(repo, "merge", "--no-ff", "claude/git-merged", "-m", "merge git-merged")
        _git(repo, "push", "origin", "main")

        # Branch whose PR was squash-merged on GitHub (still unmerged in git, Status: doing)
        _git(repo, "checkout", "-b", "claude/pr-merged")
        (repo / "handoff" / "tasks" / "pr-merged.md").write_text(
            _task_text(owner="codex:1", lease=lapsed, updated=upd_old, branch="claude/pr-merged"),
            encoding="utf-8",
        )
        _git(repo, "add", "handoff/tasks/pr-merged.md")
        _git(repo, "commit", "-m", "pr merged task")
        _git(repo, "push", "-u", "origin", "claude/pr-merged")
        _git(repo, "checkout", "main")

        # Held task: older lapsed copy on one branch, newer live copy claimed by gemini on its branch
        _git(repo, "checkout", "-b", "claude/held-old")
        (repo / "handoff" / "tasks" / "held-task.md").write_text(
            _task_text(owner="codex:old", lease=lapsed, updated=upd_old, branch="task/held-task"),
            encoding="utf-8",
        )
        _git(repo, "add", "handoff/tasks/held-task.md")
        _git(repo, "commit", "-m", "old lapsed copy")
        _git(repo, "push", "-u", "origin", "claude/held-old")
        _git(repo, "checkout", "main")

        _git(repo, "checkout", "-b", "task/held-task")
        (repo / "handoff" / "tasks" / "held-task.md").write_text(
            _task_text(owner="gemini:live", lease=live_lease, updated=upd_new, branch="task/held-task"),
            encoding="utf-8",
        )
        _git(repo, "add", "handoff/tasks/held-task.md")
        _git(repo, "commit", "-m", "newer live claim")
        _git(repo, "push", "-u", "origin", "task/held-task")
        _git(repo, "checkout", "main")

        # Genuinely lapsed task (should only reassign AFTER first watcher start)
        _git(repo, "checkout", "-b", "claude/real-lapsed")
        (repo / "handoff" / "tasks" / "real-lapsed.md").write_text(
            _task_text(owner="codex:1", lease=lapsed, updated=upd_old, branch="claude/real-lapsed"),
            encoding="utf-8",
        )
        _git(repo, "add", "handoff/tasks/real-lapsed.md")
        _git(repo, "commit", "-m", "real lapsed task")
        _git(repo, "push", "-u", "origin", "claude/real-lapsed")
        _git(repo, "checkout", "main")

        # 1. Ambiguous tie in resolve_copy flags unsure
        c_a = {"text": _task_text(owner="codex:a", updated=upd_new), "source": "b1", "branch": "b1"}
        c_b = {"text": _task_text(owner="gemini:b", updated=upd_new), "source": "b2", "branch": "b2"}
        _, unsure = HL.resolve_copy("tie", [c_a, c_b])
        t.ok(bool(unsure), "conflicting copies with same newest Updated are flagged unsure", repr(unsure))

        # 2. Dispatcher checks: fetch/gh error = unsure -> do not start
        state = {
            "availability": {
                "codex": {"status": "unavailable", "unavailable_until": (now + dt.timedelta(hours=2)).isoformat(),
                          "last_ping": (now - dt.timedelta(minutes=10)).isoformat()},
                "gemini": {"status": "unavailable", "unavailable_until": (now + dt.timedelta(hours=2)).isoformat(),
                           "last_ping": (now - dt.timedelta(minutes=10)).isoformat()},
                "claude_agy": {"status": "unavailable", "unavailable_until": (now + dt.timedelta(hours=2)).isoformat(),
                               "last_ping": (now - dt.timedelta(minutes=10)).isoformat()},
                "claude": {"status": "available", "unavailable_until": None},
            },
            "limited": {
                "codex": (now + dt.timedelta(hours=2)).isoformat(),
                "gemini": (now + dt.timedelta(hours=2)).isoformat(),
                "claude_agy": (now + dt.timedelta(hours=2)).isoformat(),
            },
        }
        pinger = AgentPinger(reg, ResetClock({}), repo, state, now=lambda: now)
        launched = []
        events = []

        def fake_popen(argv, **kw):
            launched.append(list(argv))
            return FakeProc(rc=0, out="started")

        disp_fetch_err = LeaseDispatcher(
            reg, pinger, repo, dict(state), now=lambda: now, popen_fn=fake_popen,
            event_fn=events.append, fetch_fn=lambda r: "network down",
            merged_prs_fn=lambda r: ({"claude/pr-merged"}, set(), ""),
        )
        t.eq(disp_fetch_err.tick(now), [], "git fetch failure is unsure: tick does not reassign")
        t.eq(launched, [], "git fetch failure launches nothing")

        disp_gh_err = LeaseDispatcher(
            reg, pinger, repo, dict(state), now=lambda: now, popen_fn=fake_popen,
            event_fn=events.append, fetch_fn=lambda r: "",
            merged_prs_fn=lambda r: (set(), set(), "gh offline"),
        )
        t.eq(disp_gh_err.tick(now), [], "GitHub PR failure is unsure: tick does not reassign")
        t.eq(disp_gh_err.auto_dispatch(now), [], "GitHub PR failure is unsure: auto_dispatch does not start")

        # 3. First start of Watcher only records; second tick reassigns ONLY real-lapsed
        wcfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
        wcfg["providers"] = {"codex": {"auto_resume": False, "sources": [], "limit_patterns": [], "long_patterns": []}}
        w_out = tmp / "watch_out"
        w_disp = LeaseDispatcher(
            reg, pinger, repo, state, now=lambda: now, popen_fn=fake_popen,
            event_fn=events.append, fetch_fn=lambda r: "",
            merged_prs_fn=lambda r: ({"claude/pr-merged"}, set(), ""),
        )
        w = Watcher(wcfg, w_out, repo, now=lambda: now, home=str(tmp), dispatcher=w_disp)
        w.state.update(state)
        w.dispatcher.state = w.state
        w.state["jobs"].append({"id": "stale-session", "kind": "resume", "status": "pending",
                                "due": (now - dt.timedelta(seconds=1)).isoformat(),
                                "provider": "codex", "session": "old"})
        w.tick()
        t.eq(w.state["jobs"][-1]["status"], "skipped",
             "legacy session resume cannot bypass the live task board")
        t.ok(bool(w.state.get("baseline_at")) and launched == [],
             "first start of watcher only records baseline and does not reassign",
             repr((w.state.get("baseline_at"), launched, events[-3:])))
        t.ok("deleted-on-main" not in (w.state.get("seen_tasks") or {}),
             "stale worktree checkout does not resurrect task deleted on main",
             repr(w.state.get("seen_tasks")))

        # Second tick: an expired lease is not proof its worker has stopped.
        w.tick()
        reassigned = [e for e in events if e.startswith("REASSIGN ")]
        t.ok(not reassigned and not launched,
             "second tick does not reassign expired owned tasks without stop proof",
             repr(reassigned))
    finally:
        try:
            subprocess.run(["git", "worktree", "prune"], cwd=str(repo), capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception:
            pass
        shutil.rmtree(tmp, ignore_errors=True)


def run(t):
    from limitwatch.agents import AgentRegistry
    from limitwatch.reset_time import ResetClock

    reg = AgentRegistry(_load_agents_cfg())
    _check_ping(t, reg, ResetClock)
    _check_reassign_and_return(t, reg, ResetClock)
    _check_unclear_and_done(t, reg, ResetClock)
    _check_safe_start(t, reg, ResetClock)
