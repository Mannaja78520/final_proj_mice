"""Auto-dispatch: a free AI takes the next unclaimed task with no human (user 2026-12-02).

Incident 2026-12-02: Codex's limit reset at 21:46 Thai time and it sat idle until the
user asked "why does Codex have no work?". The rule: when an AI's limit resets, or it
has no running job, the watchdog (tools/ai_watch.py -> Watcher.tick ->
LeaseDispatcher.auto_dispatch) claims the next unclaimed task from the board, reads its
`Tier:` line (simple|hard, config/ai_agents.json default_tier), and starts a fresh lean
session through the vendor dispatcher with --tier. A per-AI max_parallel cap holds;
DONE tasks and tasks under another AI's live lease are never started.
Fakes only: clock, ping state, Popen, git, pid liveness, PC-wide Codex slot. No AI is called.
"""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "tools"
TITLE = "A free AI takes the next unclaimed task by itself, on the task's tier"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
BKK = dt.timezone(dt.timedelta(hours=7))


def _task(owner="", lease="", status="doing", tier="", last="aaaa1111", queue="auto"):
    return ("# demo\n\nOwner: %s\nConversation: \nLease-until: %s\nStatus: %s\nQueue: %s\n%s"
            "Updated: 2026-12-02 10:00 +0700\nBranch: claude/demo\nLast commit: %s\n\n## Next\n1. go\n"
            % (owner, lease, status, queue, ("Tier: %s\n" % tier) if tier else "", last))


class Proc:
    n = 1000

    def __init__(self):
        Proc.n += 1
        self.pid = Proc.n


@patch("limitwatch.lease_dispatch.heavy_busy", return_value=False)
def run(t, _machine_slot):
    # Managed QC can hold the actual slot. This fixture models capacity from its own jobs and leases.
    from limitwatch.agents import AgentRegistry
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger
    from limitwatch.reset_time import ResetClock
    from limitwatch.worktrees import dispatch_lock

    cfg = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
    t.ok(cfg.get("auto_dispatch") is True, "auto-dispatch is on in config/ai_agents.json", repr(cfg.get("auto_dispatch")))
    for aid in ("codex", "gemini", "claude_agy"):
        argv = " ".join(cfg["agents"][aid]["tier_dispatch"]["argv"])
        t.ok("--tier {tier}" in argv and "_dispatch.py" in argv, aid + " dispatches through its tool with --tier", argv)
    watcher = (F.CODE / "tools" / "limitwatch" / "watcher.py").read_text(encoding="utf-8")
    t.ok("self.dispatcher.auto_dispatch(now)" in watcher, "the watchdog tick runs auto-dispatch", "not wired")

    from limitwatch.quota import AgentQuota, QuotaBucket, QuotaReader
    reg = AgentRegistry(cfg)
    sample_now = dt.datetime(2026, 12, 2, 21, 40, tzinfo=BKK)
    def sample(left, age=0):
        return AgentQuota("codex", status="ok", buckets=[QuotaBucket("5h", left)],
                          observed_at=sample_now - dt.timedelta(minutes=age))
    max_cap = reg.max_parallel("codex")
    for value, want in ((10, 1), (25, 2), (49, 2), (50, max_cap)):
        t.eq(reg.quota_parallel("codex", sample(value), sample_now), min(max_cap, want),
             "quota %s%% gives bounded capacity" % value)
    t.eq(reg.quota_parallel("codex", sample(90, 31), sample_now), 1, "stale quota is conservative")
    t.eq(reg.quota_parallel("codex", None, sample_now), 1, "unknown quota is conservative")
    t.eq([reg.tier_weight(x) for x in ("simple", "normal", "hard", "unknown")], [1, 2, 3, 3],
         "tier weights increase with difficulty; unknown tier is conservative")

    cfg = json.loads(json.dumps(cfg))
    cfg["agents"]["codex"]["max_parallel"] = 1
    now = dt.datetime(2026, 12, 2, 21, 40, tzinfo=BKK)
    reset = now + dt.timedelta(minutes=6)
    far = now + dt.timedelta(hours=5)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "a-expired.md").write_text(_task(owner="codex:old", lease="2026-12-02 18:00 +0700", tier="hard"), encoding="utf-8")
        (tasks / "a-hard.md").write_text(_task(tier="hard"), encoding="utf-8")
        (tasks / "b-simple.md").write_text(_task(tier="simple"), encoding="utf-8")
        (tasks / "c-done.md").write_text(_task(owner="codex:1", status="done", last="dddd1111"), encoding="utf-8")
        (tasks / "d-live.md").write_text(_task(owner="gemini:2", lease="2026-12-02 23:00 +0700"), encoding="utf-8")
        (tasks / "e-default.md").write_text(_task(), encoding="utf-8")
        (tasks / "f-old-unqueued.md").write_text(_task(queue=""), encoding="utf-8")   # one of ~90 stale files

        launched, alive = [], set()

        def popen(argv, **kw):
            p = Proc()
            alive.add(p.pid)
            launched.append(list(argv))
            return p

        def git(*args):
            if args[:2] == ("merge-base", "--is-ancestor"):
                return (0, "", "") if args[2] == "dddd1111" else (1, "", "")
            return (0, "", "")

        state = {"limited": {"codex": reset.isoformat(), "gemini": far.isoformat(),
                             "claude": far.isoformat(), "claude_agy": far.isoformat()}}
        reg = AgentRegistry(cfg)
        pinger = AgentPinger(reg, ResetClock({}), root, state)
        disp = LeaseDispatcher(reg, pinger, root, state, popen_fn=popen, git_fn=git,
                               pid_alive_fn=lambda pid: pid in alive)

        t.ok(disp.auto_dispatch(now) == [] and not launched, "every AI limited: nothing starts", repr(launched))

        later = reset + dt.timedelta(minutes=1)          # Codex's limit resets; nobody types anything
        got = disp.auto_dispatch(later)
        t.ok("Owner: codex:old" in (tasks / "a-expired.md").read_text(encoding="utf-8"),
             "expired owned task waits when worker termination is unverified", repr(got))
        t.ok(got == [("auto_dispatch", "a-hard", "codex", "hard")], "reset: Codex takes the next task by itself", repr(got))
        t.ok(launched and "codex_dispatch.py" in " ".join(launched[-1]) and launched[-1][launched[-1].index("--tier") + 1] == "hard",
             "the task's Tier: hard reaches codex_dispatch --tier", repr(launched[-1:]))
        t.ok("--resume" not in launched[-1] and "handoff/tasks/a-hard.md" in launched[-1][-1],
             "a fresh lean session on the task file", repr(launched[-1:]))
        claimed = (tasks / "a-hard.md").read_text(encoding="utf-8")
        t.ok("Owner: codex" in claimed, "the lease is claimed before the start", claimed[:120])

        def finish(name):                                # the AI did the work: done, on origin
            f = tasks / (name + ".md")
            body = f.read_text(encoding="utf-8").replace("Status: doing", "Status: done")
            f.write_text(body.replace("Last commit: aaaa1111", "Last commit: dddd1111"), encoding="utf-8")
            alive.clear()

        t.ok(disp.auto_dispatch(later) == [], "cap 1: Codex gets no second job while one runs", repr(launched))

        finish("a-hard")                                 # Codex finished: it is idle now
        got = disp.auto_dispatch(later + dt.timedelta(minutes=1))
        t.ok(got == [("auto_dispatch", "b-simple", "codex", "simple")], "idle: Codex takes the next task", repr(got))
        t.ok(launched[-1][launched[-1].index("--tier") + 1] == "simple", "Tier: simple reaches --tier", repr(launched[-1:]))

        finish("b-simple")
        got = disp.auto_dispatch(later + dt.timedelta(minutes=2))
        t.ok(got == [], "no Tier line: assessment required before dispatch", repr(got))
        rest = disp.auto_dispatch(later + dt.timedelta(minutes=3))
        t.ok(rest == [], "nothing queued is left: nothing starts", repr(rest))
        names = {a[-1] for a in launched}
        t.ok(not any("c-done" in a or "d-live" in a or "f-old" in a for a in names),
             "done, live-lease and unqueued old tasks never start",
             repr(names))

        off = LeaseDispatcher(AgentRegistry(dict(cfg, auto_dispatch=False)), pinger, root, {"limited": {}},
                              popen_fn=popen, git_fn=git, pid_alive_fn=lambda pid: False)
        (tasks / "g-new.md").write_text(_task(), encoding="utf-8")
        t.ok(off.auto_dispatch(later) == [], "auto_dispatch false: the switch turns it off", "")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "active.md").write_text(_task(owner="codex:outside", lease="2026-12-02 23:00 +0700", queue=""), encoding="utf-8")
        (tasks / "queued.md").write_text(_task(tier="normal"), encoding="utf-8")
        balanced = json.loads(json.dumps(cfg))
        balanced["agents"]["codex"]["max_parallel"] = 2
        reg = AgentRegistry(balanced)
        state = {"limited": {}}
        pinger = AgentPinger(reg, ResetClock({}), root, state)
        disp = LeaseDispatcher(reg, pinger, root, state, popen_fn=popen, git_fn=git,
                               pid_alive_fn=lambda pid: pid in alive)
        t.eq(disp.auto_dispatch(now), [("auto_dispatch", "queued", "gemini", "normal")],
             "new work goes to less occupied eligible AI, including an external live lease")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "active.md").write_text(_task(owner="codex:outside", lease="2026-12-02 23:00 +0700", queue=""), encoding="utf-8")
        for name in ("queued-a", "queued-b"):
            (tasks / (name + ".md")).write_text(_task(tier="normal"), encoding="utf-8")
        class MixedQuota:
            def read_all(self, at):
                return {aid: AgentQuota(aid, status="ok", buckets=[QuotaBucket("5h", left)], observed_at=at)
                        for aid, left in (("codex", 10), ("gemini", 90), ("claude", 0), ("claude_agy", 0))}
        reg = AgentRegistry(cfg)
        state = {"limited": {"claude": far.isoformat(), "claude_agy": far.isoformat()}}
        pinger = AgentPinger(reg, ResetClock({}), root, state)
        disp = LeaseDispatcher(reg, pinger, root, state, popen_fn=popen, git_fn=git,
                               quota_reader=MixedQuota(), pid_alive_fn=lambda pid: pid in alive)
        got = disp.auto_dispatch(now)
        t.eq([x[2] for x in got], ["gemini", "gemini"],
             "low-quota busy Codex stays active while higher-quota Gemini takes queued work")
        t.ok((tasks / "active.md").read_text(encoding="utf-8").find("codex:outside") >= 0,
             "lower concurrency never stops the already active task")

    # When quota returns before the announced reset, the watcher starts the waiting task for every AI.
    for aid in cfg["agents"]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tasks = root / "handoff" / "tasks"
            tasks.mkdir(parents=True)
            (tasks / "waiting.md").write_text(_task(tier="simple"), encoding="utf-8")
            reg = AgentRegistry(cfg)
            marked = now - dt.timedelta(minutes=2)
            state = {"limited": dict.fromkeys(reg.ids(), far.isoformat()),
                     "limit_observed_at": dict.fromkeys(reg.ids(), marked.isoformat())}
            seen = {"at": marked - dt.timedelta(minutes=1)}

            def back(agent, at):
                return AgentQuota(agent, "ok", [QuotaBucket("5h", 90), QuotaBucket("week", 90)],
                                  observed_at=seen["at"]) if agent == aid else None
            pinger = AgentPinger(reg, ResetClock({}), root, state, popen_fn=popen, quota_fn=back)
            disp = LeaseDispatcher(reg, pinger, root, state, popen_fn=popen, git_fn=git,
                                   pid_alive_fn=lambda pid: pid in alive)
            pinger.tick(now)
            t.eq(disp.auto_dispatch(now), [], "a reading from before the limit keeps work waiting for " + aid)
            seen["at"] = now
            pinger.tick(now)
            t.eq([x[1:3] for x in disp.auto_dispatch(now)], [("waiting", aid)],
                 "waiting work starts on %s hours before its announced reset" % aid)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "codex-refilled.md").write_text(_task(tier="simple"), encoding="utf-8")
        rollout = root / ".codex" / "sessions" / "rollout-limited.jsonl"
        rollout.parent.mkdir(parents=True)
        marked = now - dt.timedelta(minutes=2)
        rollout.write_text(json.dumps({"timestamp": marked.isoformat(), "payload": {"rate_limits": {
            "primary": {"used_percent": 100, "resets_at": far.timestamp()},
            "secondary": {"used_percent": 10},
        }}}) + "\n", encoding="utf-8")
        state = {"limited": dict.fromkeys(reg.ids(), far.isoformat()),
                 "limit_observed_at": dict.fromkeys(reg.ids(), marked.isoformat())}
        rpc_calls = []
        rpc_up = True

        def rpc(argv, timeout):
            rpc_calls.append(argv)
            if not rpc_up:
                return None
            return {"rateLimits": {"primary": {"usedPercent": 20, "resetsAt": far.timestamp()},
                                   "secondary": {"usedPercent": 10}}}

        reader = QuotaReader(reg, home=root, run_fn=lambda *_: (1, "", "fixture"), rpc_fn=rpc, watch_state=state)
        pinger = AgentPinger(reg, ResetClock({}), root, state, quota_fn=reader.read_live, popen_fn=popen)
        disp = LeaseDispatcher(reg, pinger, root, state, popen_fn=popen, git_fn=git, quota_reader=reader,
                               pid_alive_fn=lambda pid: pid in alive)
        pinger.tick(now)
        t.ok(pinger.is_available("codex", now), "a live Codex probe clears the saved quota limit", repr(state["limited"]))
        launch_at = now + dt.timedelta(minutes=2)
        got = disp.auto_dispatch(launch_at)
        t.eq([x[1:3] for x in got], [("codex-refilled", "codex")],
             "auto-dispatch uses live Codex quota after the recovery probe cache expires")
        with patch.object(disp.completion.procs, "stop", return_value=False) as stop:
            running_at = launch_at + dt.timedelta(minutes=1)
            quotas = reader.read_all(running_at)
            t.eq(disp.check_auto_jobs(running_at, quotas=quotas), [], "running work has no quota handoff")
            t.ok(len(rpc_calls) == 3 and "codex-refilled" in state["auto_jobs"] and "codex" not in state["limited"],
                 "the next job check probes again and preserves the running Codex worker", repr(rpc_calls))
            outage = running_at + dt.timedelta(minutes=1)
            rpc_up = False
            quotas = reader.read_all(outage)
            t.eq(quotas["codex"].status, "unknown", "an exhausted rollout predating recovery cannot supply outage quota")
            t.eq(disp.check_auto_jobs(outage, quotas=quotas), [], "RPC outage has no quota handoff")
            t.ok(len(rpc_calls) == 4 and "codex-refilled" in state["auto_jobs"] and "codex" not in state["limited"],
                 "post-recovery outage leaves the running worker alone", repr(rpc_calls))
            t.eq(stop.call_count, 0, "neither check tries to stop the running Codex worker")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        marked = now - dt.timedelta(seconds=reg.unavailable_recheck + 1)
        rollout = root / ".codex" / "sessions" / "rollout-limited.jsonl"
        rollout.parent.mkdir(parents=True)
        rollout.write_text(json.dumps({"timestamp": marked.isoformat(), "payload": {"rate_limits": {
            "primary": {"used_percent": 100, "resets_at": far.timestamp()},
            "secondary": {"used_percent": 10},
        }}}) + "\n", encoding="utf-8")
        state = {"limited": {"codex": far.isoformat()}, "limit_observed_at": {"codex": marked.isoformat()}}
        sender = AgentPinger(reg, ResetClock({}), root, json.loads(json.dumps(state)))
        snapshot = sender.limit_snapshot("codex")
        refilled = AgentQuota("codex", "ok", [QuotaBucket("5h", 80), QuotaBucket("week", 90)],
                              observed_at=now, live=True)
        t.ok(sender.reconcile_quota("codex", refilled, now), "send sees early Codex recovery")
        reader = QuotaReader(reg, home=root, run_fn=lambda *_: (1, "", "fixture"),
                             rpc_fn=lambda *_: None, watch_state=state)
        pinger = AgentPinger(reg, ResetClock({}), root, state)
        sent = Proc()
        disp = LeaseDispatcher(reg, pinger, root, state, popen_fn=popen, git_fn=git, quota_reader=reader,
                               pid_alive_fn=lambda pid: pid == sent.pid)
        disp.completion.hand_in({"task": "sent", "agent": "codex", "pid": sent.pid, "cwd": str(root),
                                 "branch": "codex/sent", "tier": "simple", "log": str(root / "sent.log"),
                                 "quota_recovery": [snapshot, sender.state["availability"]["codex"]]})
        tick = now + dt.timedelta(seconds=1)
        t.eq(reader.read("codex", tick).min_left_percent(tick), 0, "before adoption RPC outage falls back to 0%")
        from limitwatch.pinger import TIMED_OUT
        with patch.object(pinger, "quota_fn", side_effect=reader.read), patch.object(
            pinger, "_run", return_value=(-1, TIMED_OUT)
        ):
            result = pinger.tick(tick)["codex"]
        t.eq(result["status"], "unknown", "a timed-out ping cannot confirm cached exhaustion")
        t.eq(pinger.limit_snapshot("codex"), snapshot, "cached exhaustion must not invalidate a recovery receipt")
        with patch.object(disp.completion.procs, "stop", return_value=False) as stop:
            disp.auto_dispatch(tick)
            t.eq(stop.call_count, 0, "receipt adoption keeps the newly sent Codex worker alive")
        t.eq(disp._quotas["codex"].status, "unknown", "dispatch uses refreshed quota after adopting the receipt")
        t.eq(state["auto_jobs"]["sent"]["pid"], sent.pid, "the watcher tracks the launched worker")
        t.ok("codex" not in state["limited"], "the accepted receipt clears the quota limit")

    # Review 2026-12-29: a denial written by _unclear() (low quota, ping without answer) must
    # survive a later timed-out ping during an RPC outage, also in a state file that kept it
    # only in availability. Otherwise the limit turns into "unknown" and the receipt is lost.
    for origin in ("unclear ping", "availability-only state"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = now - dt.timedelta(seconds=reg.unavailable_recheck + 1)
            rollout = root / ".codex" / "sessions" / "rollout-low.jsonl"
            rollout.parent.mkdir(parents=True)
            rollout.write_text(json.dumps({"timestamp": (first - dt.timedelta(minutes=1)).isoformat(),
                                           "payload": {"rate_limits": {
                "primary": {"used_percent": 100, "resets_at": far.timestamp()},
                "secondary": {"used_percent": 10},
            }}}) + "\n", encoding="utf-8")
            state = {"limited": {}}
            reader = QuotaReader(reg, home=root, run_fn=lambda *_: (1, "", "fixture"),
                                 rpc_fn=lambda *_: None, watch_state=state)
            pinger = AgentPinger(reg, ResetClock({}), root, state, quota_fn=reader.read)
            if origin == "unclear ping":
                with patch.object(pinger, "_run", return_value=(-1, TIMED_OUT)):
                    denied = pinger.ping("codex", first)
                t.eq(denied["status"], "unavailable", "a low reading behind an unanswered ping denies Codex")
                t.eq(state["limited"].get("codex"), denied["unavailable_until"],
                     "the denial is saved as a limit mark that board, send and AI Watch all read")
            else:
                state["availability"] = {"codex": {"status": "unavailable", "unavailable_until": far.isoformat(),
                                                   "last_ping": first.isoformat(), "reason": "quota 0% left"}}
            sender = AgentPinger(reg, ResetClock({}), root, json.loads(json.dumps(state)))
            snapshot = sender.limit_snapshot("codex")
            refilled = AgentQuota("codex", "ok", [QuotaBucket("5h", 80), QuotaBucket("week", 90)],
                                  observed_at=now, live=True)
            t.ok(sender.reconcile_quota("codex", refilled, now), origin + ": send sees early Codex recovery")
            sent = Proc()
            disp = LeaseDispatcher(reg, pinger, root, state, popen_fn=popen, git_fn=git, quota_reader=reader,
                                   pid_alive_fn=lambda pid, sent=sent: pid == sent.pid)
            disp.completion.hand_in({"task": "sent", "agent": "codex", "pid": sent.pid, "cwd": str(root),
                                     "branch": "codex/sent", "tier": "simple", "log": str(root / "sent.log"),
                                     "quota_recovery": [snapshot, sender.state["availability"]["codex"]]})
            tick = now + dt.timedelta(seconds=1)
            with patch.object(pinger, "_run", return_value=(-1, TIMED_OUT)):
                result = pinger.tick(tick)["codex"]
            t.eq(result["status"], "unknown", origin + ": a timed-out ping during the outage proves nothing")
            t.ok(pinger.has_limit("codex", tick), origin + ": the unanswered ping keeps the quota limit",
                 repr((state["limited"], state["availability"]["codex"])))
            t.eq(pinger.limit_snapshot("codex"), snapshot, origin + ": the unanswered ping keeps the receipt valid")
            with patch.object(disp.completion.procs, "stop", return_value=False) as stop:
                disp.auto_dispatch(tick)
                t.eq(stop.call_count, 0, origin + ": receipt adoption keeps the sent Codex worker alive")
            t.eq(state["auto_jobs"]["sent"]["pid"], sent.pid, origin + ": the watcher tracks the sent worker")
            t.ok("codex" not in state["limited"], origin + ": the accepted receipt clears the quota limit")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "running.md").write_text(_task(owner="codex:outside", lease="2026-12-02 23:00 +0700", tier="simple", queue=""), encoding="utf-8")
        weighted_cfg = json.loads(json.dumps(cfg))
        weighted_cfg["agents"]["codex"]["max_parallel"] = 3
        reg = AgentRegistry(weighted_cfg)
        pinger = AgentPinger(reg, ResetClock({}), root, {})
        disp = LeaseDispatcher(reg, pinger, root, {}, popen_fn=popen, git_fn=git, pid_alive_fn=lambda pid: pid in alive)
        disp._capacity_entries = disp.discover_tasks(now)
        high = {"codex": sample(90)}
        low = {"codex": sample(10)}
        t.ok(disp.has_capacity("codex", now, high, tier="simple"), "high quota admits another easy task")
        t.ok(not disp.has_capacity("codex", now, high, tier="hard"), "hard work consumes more of shared budget")
        t.ok(not disp.has_capacity("codex", now, low, tier="simple"), "low quota waits for the active task")
        t.ok(not disp.has_capacity("codex", now, high, tier="unknown"), "unknown tier uses conservative weight")

        disp._merged_branches = {disp._capacity_entries[0][1].branch}
        t.ok(disp.has_capacity("codex", now, low, tier="simple"), "the lease of a merged task keeps no AI busy")
        disp._merged_branches = set()

        out = root / "_out" / "ai_watch"
        with dispatch_lock(out) as acquired:
            t.ok(acquired, "first dispatcher can reserve admission")
            with dispatch_lock(out) as competing:
                t.ok(not competing, "another dispatcher cannot reserve before publication")
        with dispatch_lock(out) as acquired:
            t.ok(acquired, "admission opens when the first dispatcher exits")

        proc = popen([])
        disp.completion.hand_in({"task": "running", "agent": "codex", "tier": "hard", "pid": proc.pid})
        t.ok(not disp.has_capacity("codex", now, high, tier="simple"),
             "unadopted manual launch is charged at its requested tier")
        t.ok(disp.has_capacity("codex", now, high, exclude="running", tier="hard"),
             "replacement excludes the same job and its lease once")
        alive.remove(proc.pid)
        t.ok(disp.has_capacity("codex", now, high, tier="simple"), "ended inbox process leaves only the live lease")
        disp._quotas = high
        t.ok(not disp.legacy_has_capacity("codex", now), "legacy handoff waits behind a live lease")
        proc = popen([])
        disp.state["jobs"] = [{"provider": "codex", "status": "running", "pid": proc.pid}]
        t.ok(not disp.has_capacity("codex", now, high, exclude="running", tier="simple"),
             "a running legacy handoff consumes capacity for board work")
