"""AI quota on board, tier preference, failover, yield, and watcher auto start/stop (user 2026-12-10).

Fakes only (temp dirs, fake clock, fake subprocess/Popen/git/start_fn). Never starts a real AI
or a real watcher, and never reads real user ~/.codex or credentials.
"""
import datetime as dt
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "tools"
TITLE = "AI quota readers, tier prefer, failover cooldown, handoff yield, and watcher auto start/stop"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
BKK = dt.timezone(dt.timedelta(hours=7))
UTC = dt.timezone.utc

BASE_TASK = (
    "# demo\n\nOwner: {owner}\nConversation: \nLease-until: {lease}\nStatus: {status}\n"
    "Queue: {queue}\nTier: {tier}\nUpdated: {updated}\nBranch: claude/demo\nLast commit: aaaa1111\n\n"
    "## Goal\nDemo goal\n\n## Next\n1. finish work: change demo.py step by step, then run its own check\n"
)


class FakeProc:
    _seq = 5000

    def __init__(self, rc=0, alive=False):
        FakeProc._seq += 1
        self.pid = FakeProc._seq
        self._rc = rc
        self._alive = alive

    def poll(self):
        return None if self._alive else self._rc


def _git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.stdout.strip()


def run(t):
    import ai_watch
    import handoff
    import handoff_lease as L
    import handoff_live as HL
    from limitwatch.agents import AgentRegistry
    from limitwatch.failover import FailoverPolicy
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger
    from limitwatch.quota import AgentQuota, QuotaBucket, QuotaReader
    from limitwatch.reset_time import ResetClock
    from limitwatch.watcher import Watcher

    now = dt.datetime(2026, 12, 10, 23, 0, tzinfo=BKK)
    cfg = F.agents_any_work()
    reg = AgentRegistry(cfg)

    _check_quota_readers(t, reg, QuotaReader, now)
    _check_failover_and_dispatch(t, cfg, AgentRegistry, AgentPinger, FailoverPolicy, LeaseDispatcher, ResetClock, AgentQuota, QuotaBucket, now)
    _check_old_tasks_stay_asleep(t, LeaseDispatcher, AgentRegistry, L, cfg, now)
    _check_board_send_yield_and_autostart(t, ai_watch, handoff, L, HL, cfg, AgentQuota, QuotaBucket, now)
    _check_watcher_autostop(t, ai_watch, Watcher, L, cfg, now)
    _check_cmd_status_readiness(t, ai_watch, Watcher, L, cfg, AgentQuota, QuotaBucket, QuotaReader, now)
    _check_worktree_end_to_end(t, ai_watch, Watcher, LeaseDispatcher, AgentRegistry, AgentPinger, ResetClock, L, HL, cfg, now)


def _check_quota_readers(t, reg, QuotaReader, now):
    with tempfile.TemporaryDirectory(prefix="qc_quota_") as d:
        home = Path(d)
        # Codex rollout: newest file has a null premium record after a real codex record
        sess = home / ".codex" / "sessions" / "2026" / "12" / "10"
        sess.mkdir(parents=True)
        roll = sess / "rollout-2026-12-10.jsonl"
        r5h = int((now + dt.timedelta(hours=3)).timestamp())
        rwk = int((now + dt.timedelta(days=2)).timestamp())
        lines = [
            json.dumps({
                "timestamp": (now - dt.timedelta(minutes=5)).astimezone(UTC).isoformat(),
                "payload": {"rate_limits": {
                    "limit_id": "codex",
                    "primary": {"used_percent": 12.0, "window_minutes": 300, "resets_at": r5h},
                    "secondary": {"used_percent": 98.0, "window_minutes": 10080, "resets_at": rwk},
                }},
            }),
            json.dumps({
                "timestamp": now.astimezone(UTC).isoformat(),
                "payload": {"rate_limits": {"limit_id": "premium", "primary": None, "secondary": None}},
            }),
        ]
        roll.write_text("\n".join(lines) + "\n", encoding="utf-8")

        agy_json = json.dumps({
            "status": "SUCCESS",
            "command": {"name": "usage", "data": {"groups": [
                {"name": "Gemini Models", "buckets": [
                    {"window": "5h", "remaining_fraction": 0.94, "reset_time": (now + dt.timedelta(hours=4)).astimezone(UTC).isoformat()},
                    {"window": "weekly", "remaining_fraction": 0.89, "reset_time": (now + dt.timedelta(days=5)).astimezone(UTC).isoformat()},
                ]},
                {"name": "Claude and GPT models", "buckets": [
                    {"window": "weekly", "remaining_fraction": 0.50, "reset_time": (now + dt.timedelta(hours=19)).astimezone(UTC).isoformat()},
                ]},
            ]}},
        })

        agy_calls = []

        def fake_run(argv, timeout):
            agy_calls.append(list(argv))
            return 0, agy_json, ""

        qr = QuotaReader(reg, run_fn=fake_run, home=home, now=lambda: now, rpc_fn=lambda *_: None)
        gq = qr.read("gemini", now)
        t.ok(gq.status == "ok" and round(gq.min_left_percent(now)) == 89,
             "agy_usage parses Gemini Models quota", gq.format_summary(now))
        caq = qr.read("claude_agy", now)
        t.ok(caq.status == "ok" and round(caq.min_left_percent(now)) == 50,
             "agy_usage parses Antigravity Claude/GPT pool for claude_agy", caq.format_summary(now))
        t.eq(len(agy_calls), 1, "agy_usage caches raw output per argv across gemini and claude_agy")
        extra_cfg = json.loads(json.dumps(reg.cfg))
        extra_cfg["agents"]["gemini"]["usage"]["extra_groups"] = ["Claude and GPT models"]
        eq = QuotaReader(reg.__class__(extra_cfg), run_fn=fake_run, home=home, now=lambda: now).read("gemini", now)
        t.ok("Claude and GPT models" in eq.extra_pools and any("50%" in x for x in eq.format_extra_pools(now)),
             "agy_usage extra_groups still captures named pools when configured", str(eq.format_extra_pools(now)))

        cq = qr.read("codex", now)
        t.ok(cq.status == "ok" and round(cq.min_left_percent(now)) == 2 and cq.is_low(reg.min_left_percent, now),
             "codex_rollout skips null premium record and flags 2% left as low", cq.format_summary(now))
        t.ok("age 5m" in cq.format_summary(now) and "reset " in cq.format_summary(now),
             "codex quota summary includes local reset time and age", cq.format_summary(now))
        summary = cq.format_summary(now)
        t.ok("2% left" in summary and "source codex rollout" in summary and "observed " in summary,
             "quota describes remaining percent, source and observation", summary)
        stale = cq.format_summary(now + dt.timedelta(minutes=31))
        t.ok("[STALE]" in stale, "old quota explicitly marked stale", stale)

        newer = sess / "rollout-new.jsonl"
        newer.write_text(json.dumps({"timestamp": (now - dt.timedelta(minutes=1)).astimezone(UTC).isoformat(),
            "payload": {"rate_limits": {"primary": {"used_percent": 58, "resets_at": r5h}}}}) + "\n", encoding="utf-8")
        os.utime(roll, (now.timestamp(), now.timestamp()))
        os.utime(newer, ((now - dt.timedelta(minutes=2)).timestamp(),) * 2)
        current = qr.read("codex", now)
        t.eq(current.buckets[0].left_percent, 42.0,
             "codex quota uses newest observation even if an older session file was modified later")

        rpc_calls = []
        response = {"ordinaryUsageAllowed": True, "rateLimits": {
            "primary": {"usedPercent": 21, "resetsAt": r5h},
            "secondary": {"usedPercent": 3, "resetsAt": rwk},
        }}

        def rpc(argv, timeout):
            rpc_calls.append(argv)
            return response or None

        live = QuotaReader(reg, home=home, rpc_fn=rpc)
        q = live.read_live("codex", now)
        t.ok(q.live and q.observed_at == now and q.min_left_percent(now) == 79,
             "app-server reads both live Codex windows without a model turn", q.format_summary(now))
        t.eq(live.read("codex", now), q, "dispatch uses the same live data after a recovery probe")
        live.read_live("codex", now)
        t.eq(rpc_calls, [["codex", "app-server"]], "one live app-server request per pass")
        stale_at = now + dt.timedelta(hours=1)
        t.eq(QuotaReader(reg, home=home, rpc_fn=rpc).read("codex", stale_at).min_left_percent(stale_at), 79,
             "an old healthy rollout refreshes live quota")
        t.eq(QuotaReader(reg, home=home / "empty", rpc_fn=rpc).read("codex", now).min_left_percent(now), 79,
             "an absent rollout refreshes live quota")
        newer.write_text(json.dumps({"timestamp": (now - dt.timedelta(minutes=1)).isoformat(),
            "payload": {"rate_limits": {"primary": {"used_percent": 100, "resets_at": r5h}}}}) + "\n",
            encoding="utf-8")
        later = now + dt.timedelta(minutes=2)
        t.eq(live.read("codex", later).min_left_percent(later), 79,
             "ordinary Codex reads refresh live quota after the cache expires over an exhausted rollout")
        fresh = QuotaReader(reg, home=home, rpc_fn=rpc)
        t.eq(fresh.read("codex", later).min_left_percent(later), 79,
             "a fresh Codex reader probes live quota over a 0% rollout with a future reset")
        response["ordinaryUsageAllowed"] = False
        later += dt.timedelta(minutes=2)
        t.eq(live.read_live("codex", later).status, "blocked", "a provider denial cannot be replaced by cached rollout data")
        response.clear()
        outage = later + dt.timedelta(minutes=2)
        t.eq(live.read_live("codex", outage).min_left_percent(outage), 0,
             "an unavailable app-server falls back to a timestamped rollout")
        for state in ({"last_quota_recovery": {"codex": now.isoformat()}},
                      {"availability": {"codex": {"last_ok": now.isoformat()}}}):
            recovered = QuotaReader(reg, home=home, rpc_fn=rpc, watch_state=state)
            q = recovered.read("codex", outage)
            t.ok(q.status == "unknown" and not q.is_low(reg.min_left_percent, outage) and not q.active_buckets(outage),
                 "a successful observation supersedes the exhausted rollout during an RPC outage", repr(state))
        newer.write_text(json.dumps({"timestamp": later.isoformat(), "payload": {"rate_limits": {
            "primary": {"used_percent": 100, "resets_at": r5h},
        }}}) + "\n", encoding="utf-8")
        t.eq(recovered.read("codex", outage).min_left_percent(outage), 0,
             "a new exhaustion reading after recovery still blocks Codex during an RPC outage")

        claude = QuotaReader(reg, run_fn=lambda *_: (0, "Current session: 20% used\n"
                             "Current week (all models): 40% used\nCurrent week (Opus): 100% used\n", ""))
        scoped = claude.read("claude", now)
        t.eq(scoped.min_left_percent(now), 60.0, "normal Claude capacity still uses the shared windows")
        t.eq(min(b.left_percent for b in scoped.recovery_buckets), 0.0, "Claude model-only limits count for early recovery")

        # the statusline reader stays for a PC without the CLI; the shipped config uses claude_usage
        qr.registry.agents["claude"]["usage"] = {"kind": "statusline_json", "path": "~/.claude/statusline.json"}
        clq = qr.read("claude", now)
        t.eq(clq.status, "unknown", "claude quota is unknown when no official statusline JSON exists")

        # Official statusline JSON when present
        sl = home / ".claude" / "statusline.json"
        sl.parent.mkdir(parents=True)
        sl.write_text(json.dumps({
            "timestamp": (now - dt.timedelta(minutes=2)).astimezone(UTC).isoformat(),
            "rate_limits": {"five_hour": {"used_percentage": 40, "resets_at": r5h}},
        }), encoding="utf-8")
        clq2 = qr.read("claude", now)
        t.ok(clq2.status == "ok" and round(clq2.min_left_percent(now)) == 60,
             "claude statusline_json parses official rate_limits when present", clq2.format_summary(now))


def _check_failover_and_dispatch(t, cfg, AgentRegistry, AgentPinger, FailoverPolicy, LeaseDispatcher, ResetClock, AgentQuota, QuotaBucket, now):
    import handoff_lease as L
    reg = AgentRegistry(json.loads(json.dumps(cfg)))
    reg = AgentRegistry.load(F.CODE / "config" / "ai_agents.json")      # the real policy
    t.eq(reg.prefer_order("normal")[0], "codex", "normal tier prefers codex first")
    t.eq(reg.prefer_order("hard"), ["codex", "gemini", "claude_agy", "claude"],
         "hard work goes to the others first, Claude last")
    t.ok(reg.takes("claude", "") and reg.takes("claude", "implementer") and reg.takes("claude", "reviewer")
         and reg.takes("codex", "") and reg.takes("gemini", "implementer"),
         "All capable providers can implement; explicit independent review is enforced")
    reg = AgentRegistry(json.loads(json.dumps(cfg)))

    with tempfile.TemporaryDirectory(prefix="qc_failover_") as d:
        root = Path(d)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "t-norm.md").write_text(
            BASE_TASK.format(owner="", lease="", status="doing", queue="auto", tier="normal",
                             updated="2026-12-10 22:00 +0700"),
            encoding="utf-8",
        )
        (tasks / "t-unqueued.md").write_text(
            BASE_TASK.format(owner="", lease="", status="doing", queue="", tier="normal",
                             updated="2026-12-10 22:00 +0700"),
            encoding="utf-8",
        )

        # Codex has 2% left (< 3%), so auto_dispatch for normal skips codex and picks claude
        class FakeQR:
            def __init__(self, left_map):
                self.left_map = left_map

            def read(self, aid, when=None):
                return AgentQuota(aid, "ok", [QuotaBucket("5h", self.left_map.get(aid, 80), now + dt.timedelta(hours=2))], observed_at=now)

            def read_all(self, when=None):
                return {aid: self.read(aid, when) for aid in reg.ids()}

        state = {}
        pinger = AgentPinger(reg, ResetClock({}), root, state, now=lambda: now)
        fo = FailoverPolicy(reg, state, clock=ResetClock({}))
        procs = []

        def fake_popen(argv, **kw):
            p = FakeProc(rc=0, alive=True)
            procs.append((list(argv), p))
            return p

        def fake_git(*args):
            if args[:2] == ("merge-base", "--is-ancestor"):
                return (1, "", "")
            return (0, "", "")

        disp = LeaseDispatcher(reg, pinger, root, state, now=lambda: now, popen_fn=fake_popen,
                               git_fn=fake_git, quota_reader=FakeQR({"codex": 2, "claude": 75, "gemini": 90, "claude_agy": 70}),
                               failover=fo)
        # Work started outside this watcher must use capacity; tracked jobs count once.
        live = L.Task("outside", BASE_TASK.format(owner="gemini:external", lease="2026-12-11 00:00 +0700",
                      status="doing", queue="", tier="normal", updated="2026-12-10 22:00 +0700"))
        entries = [("outside", live, {})]
        t.eq(disp.running_jobs(entries, now), {"gemini": 1}, "external live lease counts toward capacity")
        stale = L.Task("stale", BASE_TASK.format(owner="codex", lease="2026-12-10 22:00 +0700",
                       status="doing", queue="", tier="normal", updated="2026-12-10 21:00 +0700"))
        t.eq(disp.running_jobs(entries + [("stale", stale, {})], now), {"gemini": 1}, "expired lease is not active")
        got = disp.auto_dispatch(now)
        t.eq(got, [("auto_dispatch", "t-norm", "gemini", "normal")],
             "auto_dispatch skips low-quota codex, picks next in normal prefer order, ignores unqueued")

        tracked = L.Task("t-norm", BASE_TASK.format(owner="gemini", lease="2026-12-11 00:00 +0700",
                         status="doing", queue="auto", tier="normal", updated="2026-12-10 22:00 +0700"))
        t.eq(disp.running_jobs([("t-norm", tracked, {})], now), {"gemini": 1},
             "tracked job and its live lease count once")

        # Claude kept for decision / review work (user 2026-12-11): a plain task skips it, a review task may use it
        held, started = (tasks / "t-norm.md").read_bytes(), len(procs)
        kept = json.loads(json.dumps(cfg))
        kept["agents"]["claude"]["auto_roles"] = ["reviewer"]
        # A reviewer of another vendor than the author (review-routing-1213): Written-by: names who wrote the work.
        # None free -> no dispatch and a NO_INDEPENDENT_REVIEW event, never a pass.
        usual = {"codex": 2, "claude": 75, "gemini": 90, "claude_agy": 70}
        for role, wrote, left, want in (("", "", usual, "gemini"), ("reviewer", "", usual, "gemini"),
                                        ("reviewer", "codex:ai-watch", usual, "gemini"),
                                        ("reviewer", "claude", usual, "gemini"),
                                        ("reviewer", "claude", {"codex": 75, "claude": 75, "gemini": 90, "claude_agy": 70}, "gemini"),
                                        ("reviewer", "claude", {"codex": 2, "claude": 75, "gemini": 2, "claude_agy": 70}, None)):
            extra = ("Role: %s\n" % role if role else "") + ("Written-by: %s\n" % wrote if wrote else "")
            (tasks / "t-norm.md").write_text(
                BASE_TASK.format(owner="", lease="", status="doing", queue="auto", tier="normal",
                                 updated="2026-12-10 22:00 +0700")
                .replace("Tier:", extra + "Tier:", 1), encoding="utf-8")
            kreg, kstate, said = AgentRegistry(kept), {}, []
            kpinger = AgentPinger(kreg, ResetClock({}), root, kstate, now=lambda: now)
            kdisp = LeaseDispatcher(kreg, kpinger, root, kstate, now=lambda: now, popen_fn=fake_popen, git_fn=fake_git,
                                    quota_reader=FakeQR(left), event_fn=said.append,
                                    failover=FailoverPolicy(kreg, kstate, clock=ResetClock({})))
            got = kdisp.auto_dispatch(now)
            if want:
                t.eq(got, [("auto_dispatch", "t-norm", want, "normal")],
                     "role %r written by %r goes to %s" % (role, wrote, want))
            else:
                t.eq(got, [], "a Claude-written review waits when only Claude is free")
                t.ok(any(s.startswith("NO_INDEPENDENT_REVIEW t-norm") and "Claude Duet" in s for s in said),
                     "the wait says no independent reviewer is free", str(said))
        t.ok(reg.same_vendor("claude:x", "claude") and not reg.same_vendor("codex", "gemini")
             and not reg.same_vendor("claude", "") and not reg.same_vendor("nobody", "claude"),
             "same_vendor matches owners by vendor; unknown or empty is never the same")
        (tasks / "t-norm.md").write_bytes(held)      # the cases below go on from the first dispatch
        del procs[started:]

        # Transient error: retry same AI (bounded)
        log_path = Path(state["auto_jobs"]["t-norm"]["log"])
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text("503 temporarily unavailable\n", encoding="utf-8")
        procs[-1][1]._alive = False
        procs[-1][1]._rc = 1
        got2 = disp.check_auto_jobs(now + dt.timedelta(minutes=1))
        t.eq(got2, [("retry", "t-norm", "gemini", "normal")], "transient error retries the same AI")

        # Limit hit: moves immediately to next AI of the same tier (gemini; codex still low)
        log_path = Path(state["auto_jobs"]["t-norm"]["log"])
        log_path.write_text("You hit your usage limit. Resets in 2 hours.\n", encoding="utf-8")
        procs[-1][1]._alive = False
        procs[-1][1]._rc = 1
        got3 = disp.check_auto_jobs(now + dt.timedelta(minutes=2), quotas=disp.quota_reader.read_all(now))
        t.eq(got3, [("failover", "t-norm", "claude", "normal")], "limit hit moves task to next AI of same tier")

        # N consecutive failures -> pause AI for cooldown
        fo2 = FailoverPolicy(reg, state)
        for i in range(fo2.pause_after_failures):
            r = fo2.record_outcome("gemini", "t-norm", 1, "crash", now + dt.timedelta(minutes=3 + i), tier="normal")
        t.ok(fo2.is_paused("gemini", now + dt.timedelta(minutes=6)) and r["paused"],
             "after N consecutive failures, AI is paused for cooldown", str(r))


def _check_old_tasks_stay_asleep(t, LeaseDispatcher, AgentRegistry, L, cfg, now):
    """The watcher starts by itself: an old unfinished task must not be handed on, queued or just-lapsed work may."""
    disp = LeaseDispatcher(AgentRegistry(cfg), None, Path("."), {}, now=lambda: now)
    def task(lease, queue=""):
        text = "# t\n\nOwner: codex:x\nLease-until: %s\nQueue: %s\nStatus: doing\n" % (lease, queue)
        return L.Task("t", text)
    lapsed = L.stamp(now - dt.timedelta(hours=1))
    stale = L.stamp(now - dt.timedelta(days=5))
    got = [disp._in_flight(task(*a), now) for a in ((lapsed,), (stale,), ("",), (stale, "auto"))]
    t.eq(got, [True, False, False, True], "only just-lapsed or queued tasks may move to another AI")


def _check_board_send_yield_and_autostart(t, ai_watch, handoff, L, HL, cfg, AgentQuota, QuotaBucket, now):
    tmp = Path(tempfile.mkdtemp(prefix="qc_failover_cli_"))
    origin = tmp / "origin.git"
    repo = tmp / "repo"
    old_h = (handoff.ROOT, handoff.TASKS, handoff._ensure_watcher)
    old_watch_setting = os.environ.get("MICE_NO_AUTO_WATCH")
    try:
        subprocess.run(["git", "init", "--bare", str(origin)], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        subprocess.run(["git", "clone", str(origin), str(repo)], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        _git(repo, "config", "user.email", "qc@example.com")
        _git(repo, "config", "user.name", "QC")
        _git(repo, "checkout", "-b", "main")
        (repo / "handoff" / "tasks").mkdir(parents=True)
        (repo / "config").mkdir(parents=True)
        (repo / "config" / "ai_agents.json").write_text(json.dumps(F.agents_any_work()), encoding="utf-8")
        shutil.copyfile(F.CODE / "config" / "ai_watch.json", repo / "config" / "ai_watch.json")
        tfile = repo / "handoff" / "tasks" / "work1.md"
        tfile.write_text(
            BASE_TASK.format(owner="codex:1", lease=L.stamp(now + dt.timedelta(minutes=30)),
                             status="doing", queue="", tier="normal", updated=L.stamp(now)),
            encoding="utf-8",
        )
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "init")
        _git(repo, "push", "-u", "origin", "main")

        watch_starts = []
        handoff.ROOT, handoff.TASKS = repo, repo / "handoff" / "tasks"
        handoff._ensure_watcher = lambda root: watch_starts.append(str(root)) or True
        os.environ.pop("MICE_NO_AUTO_WATCH", None)

        # yield releases lease, sets Queue: auto + Queue-reason, and triggers watcher ensure
        buf = io.StringIO()
        with redirect_stdout(buf):
            handoff.yield_cmd(["work1", "--agent", "codex:1", "--reason", "low quota"])
        ytext = tfile.read_text(encoding="utf-8")
        ytask = L.Task("work1", ytext)
        t.ok(ytask.owner == "" and ytask.f.get("Queue") == "auto" and ytask.f.get("Queue-reason") == "low quota",
             "yield releases lease and queues task with reason", ytext[:200])
        t.eq(len(watch_starts), 1, "yield ensures watcher is running")

        # board renders QUEUED section with reason and paused AI
        state_dir = repo / "_out" / "ai_watch"
        state_dir.mkdir(parents=True)
        (state_dir / "state.json").write_text(json.dumps({
            "failover": {
                "paused_until": {"gemini": (now + dt.timedelta(minutes=10)).astimezone(UTC).isoformat()},
                "pause_reason": {"gemini": "3 failures in a row"},
            }
        }), encoding="utf-8")

        class FakeQR:
            def read(self, aid, when=None):
                left = 2 if aid == "codex" else 80
                real = when or dt.datetime.now().astimezone()   # send reads the real clock: a fixed reset time expired the day after it was written
                return AgentQuota(aid, "ok", [QuotaBucket("5h", left, real + dt.timedelta(hours=1))], observed_at=real)

        ais = HL.ai_statuses(repo, now, quota_reader=FakeQR())
        t.ok(any("gemini | ON, paused until" in line and "3 failures in a row" in line for line in ais),
             "board shows paused AI and cooldown reason", str(ais))
        t.ok(any("codex |" in line and "2%" in line and "[LOW" in line for line in ais),
             "board shows low quota percent and reset time", str(ais))
        dispatcher, quotas = HL.provider_readings(repo, now, FakeQR())
        held_lines = HL.provider_lines(dispatcher, quotas, now, True)
        t.ok(all("tier fit none" in next(line for line in held_lines if line.startswith(aid + " |"))
                 for aid in ("codex", "gemini")), "low quota and cooldown leave no startable tier", str(held_lines))
        dispatcher.registry.set_enabled("claude", False)
        off = next(line for line in HL.provider_lines(dispatcher, quotas, now, True) if line.startswith("claude |"))
        t.ok("claude | OFF" in off and "tier fit none" in off, "disabled provider has no startable tier", off)
        dispatcher.registry.set_enabled("claude", True)
        quotas["codex"] = AgentQuota("codex", "ok", [QuotaBucket("5h", 80, now + dt.timedelta(hours=1))], observed_at=now)
        held = L.Task("heavy", "Owner: codex\nTier: hard\nLease-until: %s\n" % L.stamp(now + dt.timedelta(minutes=30)))
        dispatcher._capacity_entries = [(held.name, held, {})]
        codex = next(line for line in HL.provider_lines(dispatcher, quotas, now, True) if line.startswith("codex |"))
        t.ok("codex | ON | 5h 80% left" in codex and "slots 1/" in codex and "tier fit none" in codex,
             "quota can be open when active weight leaves no compatible tier", codex)
        gated = L.Task(held.name, L.set_field(held.text, "Waiting-for", "person"))
        dispatcher._capacity_entries = [(gated.name, gated, {})]
        codex = next(line for line in HL.provider_lines(dispatcher, quotas, now, True) if line.startswith("codex |"))
        t.ok("slots 0/" in codex and "tier fit simple" in codex, "a person-only lease leaves capacity for independent work", codex)

        rendered = HL.render({
            "now": now, "repos": [], "fetch_error": "", "github_error": "", "github": {},
            "copies": {"work1": [{"text": ytext, "source": "checkout repo", "branch": ""}]},
            "unpushed": [], "ais": ais,
        })
        t.ok("== QUEUED" in rendered and "reason: low quota" in rendered,
             "board lists queued unfinished tasks with reason", rendered)

        # send --dry-run skips low-quota codex for normal tier and chooses claude
        _git(repo, "checkout", "-b", "claude/demo")       # the branch the file names; on main send refuses
        buf = io.StringIO()
        with redirect_stdout(buf):
            handoff.send_cmd(["work1", "--tier", "normal", "--dry-run"], quota_reader=FakeQR())
        _git(repo, "checkout", "main")
        sout = buf.getvalue()
        t.ok("skipped codex: quota low" in sout and "chosen claude (tier normal)" in sout,
             "send skips low-quota AI and follows tier prefer order", sout)

        # claim, queue, send (real) all ensure watcher is running
        handoff.cmd_queue("work1", "normal")
        t.eq(len(watch_starts), 2, "queue ensures watcher is running")

        # ensure_running: respects auto_start=false and is idempotent when pid alive
        wcfg = json.loads((repo / "config" / "ai_watch.json").read_text(encoding="utf-8"))
        wcfg["control"]["auto_start"] = False
        off_cfg = tmp / "off.json"
        off_cfg.write_text(json.dumps(wcfg), encoding="utf-8")
        started = []
        t.eq(ai_watch.ensure_running(root=repo, cfg_path=off_cfg, out_dir=tmp / "wout",
                                     start_fn=lambda a: started.append(a) or True),
             False, "auto_start=false disables watcher auto-start")
        t.eq(started, [], "no start call when auto_start=false")

        wcfg["control"]["auto_start"] = True
        on_cfg = tmp / "on.json"
        on_cfg.write_text(json.dumps(wcfg), encoding="utf-8")
        t.eq(ai_watch.ensure_running(root=repo, cfg_path=on_cfg, out_dir=tmp / "wout",
                                     start_fn=lambda a: started.append(a) or True),
             True, "auto_start=true starts watcher when not running")
        t.eq(len(started), 1, "start_fn called once")
        (tmp / "wout").mkdir(parents=True, exist_ok=True)
        (tmp / "wout" / "watcher.pid").write_text(str(os.getpid()), encoding="utf-8")
        t.eq(ai_watch.ensure_running(root=repo, cfg_path=on_cfg, out_dir=tmp / "wout",
                                     start_fn=lambda a: started.append(a) or True),
             True, "ensure_running is idempotent when watcher already running")
        t.eq(len(started), 1, "second ensure_running does not start a second watcher")
    finally:
        handoff.ROOT, handoff.TASKS, handoff._ensure_watcher = old_h
        if old_watch_setting is not None:
            os.environ["MICE_NO_AUTO_WATCH"] = old_watch_setting
        shutil.rmtree(tmp, ignore_errors=True)


def _check_watcher_autostop(t, ai_watch, Watcher, L, cfg, now):
    with tempfile.TemporaryDirectory(prefix="qc_autostop_") as d:
        root = Path(d)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        wcfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
        wcfg["providers"] = {"codex": {"auto_resume": False, "sources": [], "limit_patterns": [], "long_patterns": []}}
        out = root / "out"
        w = Watcher(wcfg, out, root, now=lambda: now, home=d)
        t.eq(w.has_active_work(now), False, "watcher sees no active work when idle")

        # Live lease -> active
        tfile = tasks / "t1.md"
        tfile.write_text(BASE_TASK.format(owner="claude:1", lease=L.stamp(now + dt.timedelta(minutes=20)),
                                          status="doing", queue="", tier="simple", updated=L.stamp(now)), encoding="utf-8")
        t.eq(w.has_active_work(now), True, "live lease counts as active work")

        # Expired unqueued lease -> idle
        tfile.write_text(BASE_TASK.format(owner="claude:1", lease=L.stamp(now - dt.timedelta(minutes=20)),
                                          status="doing", queue="", tier="simple", updated=L.stamp(now)), encoding="utf-8")
        t.eq(w.has_active_work(now), False, "expired unqueued lease is idle")

        from limitwatch.agents import AgentRegistry
        from limitwatch.quota import QuotaReader

        reader = QuotaReader(AgentRegistry(cfg), home=d, run_fn=lambda *_: (1, "", "fixture"), rpc_fn=lambda *_: None)
        watched = Watcher(wcfg, out, root, now=lambda: now, home=d, agents_cfg=cfg, quota_reader=reader)
        watched.dispatcher.owner_stopped = lambda *args: True
        watched.state["limited"]["claude"] = (now + dt.timedelta(hours=4)).isoformat()
        t.eq(watched.has_active_work(now), True, "watcher stays on for a recently expired, verified stopped and limited owner")
        watched.dispatcher.owner_stopped = lambda *args: False
        t.eq(watched.has_active_work(now), False, "a limit does not prove the expired owner's process stopped")
        watched.dispatcher.owner_stopped = lambda *args: True
        watched.state["limited"].clear()
        denial = {"status": "unavailable", "unavailable_until": (now + dt.timedelta(hours=4)).isoformat(),
                  "reason": "quota 0% left"}
        watched.state["availability"]["claude"] = denial
        t.eq(watched.has_active_work(now), True, "a confirmed quota denial from a ping keeps the watcher on")
        denial["reason"] = "program not found"
        t.eq(watched.has_active_work(now), False, "a missing program is not evidence of a quota wait")

        # Queued task -> active
        tfile.write_text(BASE_TASK.format(owner="", lease="", status="doing", queue="auto",
                                          tier="simple", updated=L.stamp(now)), encoding="utf-8")
        t.eq(w.has_active_work(now), True, "queued task counts as active work")

        # Person wait stays active until notified, then lets watcher auto-stop; non-person wait auto-stops immediately
        out.mkdir(parents=True, exist_ok=True)
        person_unnotified = (
            L.set_field(BASE_TASK.format(owner="", lease="", status="blocked", queue="",
                                         tier="simple", updated=L.stamp(now)), "Waiting-for", "person")
            + "\n## Blocked\nDecision: Approve layout\nStep: Continue wiring\n"
        )
        tfile.write_text(person_unnotified, encoding="utf-8")
        t.eq(watched.has_active_work(now), True, "watcher stays active while a person gate still needs notice")
        watched.dispatcher.notice_person(L.Task("t1", person_unnotified), local_path=str(tfile))
        person_notified = (
            L.set_field(BASE_TASK.format(owner="claude:1", lease=L.stamp(now + dt.timedelta(minutes=20)),
                                         status="doing", queue="auto", tier="simple", updated=L.stamp(now)),
                        "Waiting-for", "person")
            + "\n## Blocked\nDecision: Approve layout\nStep: Continue wiring\n"
        )
        tfile.write_text(person_notified, encoding="utf-8")
        t.eq(watched.has_active_work(now), False, "notified person wait lets watcher auto-stop even with live lease or auto queue")
        hardware_wait = L.set_field(
            BASE_TASK.format(owner="claude:1", lease=L.stamp(now + dt.timedelta(minutes=20)),
                             status="doing", queue="auto", tier="simple", updated=L.stamp(now)),
            "Waiting-for", "hardware",
        )
        tfile.write_text(hardware_wait, encoding="utf-8")
        t.eq(watched.has_active_work(now), False, "non-person wait lets watcher with dispatcher auto-stop")
        t.eq(w.has_active_work(now), False, "non-person wait lets watcher without dispatcher auto-stop")

        # cmd_run exits by itself when idle (in-process with fake make, no real subprocess)
        tfile.unlink()
        old_make = ai_watch.make
        old_refresh = ai_watch.refresh_board
        old_nap = ai_watch.nap
        napped = []
        try:
            ai_watch.make = lambda args: w
            ai_watch.refresh_board = lambda watcher: None
            ai_watch.nap = lambda watcher, stop: (napped.append(True), stop.write_text("off", encoding="utf-8"))
            rc = ai_watch.cmd_run(type("A", (), {"config": None, "out": str(out)})())
            t.eq(rc, 0, "cmd_run exits cleanly when idle")
            t.ok(not napped and any("WATCHER AUTO-STOP" in e for e in w.state["events"]),
                 "cmd_run logs WATCHER AUTO-STOP when idle without sleeping", str(w.state["events"]))
        finally:
            ai_watch.make = old_make
            ai_watch.refresh_board = old_refresh
            ai_watch.nap = old_nap


def _check_cmd_status_readiness(t, ai_watch, Watcher, L, cfg, AgentQuota, QuotaBucket, QuotaReader, now):
    with tempfile.TemporaryDirectory(prefix="qc_status_ready_") as d:
        root = Path(d)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        (root / "config").mkdir(parents=True)
        (root / "config" / "ai_agents.json").write_text(json.dumps(cfg), encoding="utf-8")
        wcfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
        wcfg["agents_config"] = "config/ai_agents.json"
        wcfg["providers"] = {"codex": {"auto_resume": False, "sources": [], "limit_patterns": [], "long_patterns": []}}
        cfg_path = root / "config" / "ai_watch.json"
        cfg_path.write_text(json.dumps(wcfg), encoding="utf-8")

        (tasks / "t1.md").write_text(
            BASE_TASK.format(owner="claude:1", lease=L.stamp(now + dt.timedelta(minutes=20)),
                             status="doing", queue="", tier="simple", updated=L.stamp(now)),
            encoding="utf-8",
        )
        out = root / "custom_out"
        out.mkdir(parents=True)
        state = {
            "limited": {
                "claude": (now + dt.timedelta(hours=2)).isoformat(),
                "gemini": (now + dt.timedelta(hours=2)).isoformat(),
            },
            "limit_observed_at": {
                "claude": (now - dt.timedelta(minutes=30)).isoformat(),
                "gemini": (now - dt.timedelta(minutes=30)).isoformat(),
            },
            "availability": {},
            "events": [],
            "jobs": [],
            "goals": {},
            "reassigned": {},
            "auto_jobs": {},
        }
        state_path = out / "state.json"
        state_path.write_text(json.dumps(state), encoding="utf-8")
        state_before = state_path.read_bytes()
        (out / "provider_disabled").mkdir(parents=True)
        (out / "provider_disabled" / "codex").write_text("off\n", encoding="utf-8")

        def fake_quota(self, aid, when=None):
            at = when or now
            if aid == "claude":
                return AgentQuota(aid, "ok", [QuotaBucket("5h", 85, at + dt.timedelta(hours=3))], observed_at=at, live=True)
            if aid == "codex":
                return AgentQuota(aid, "ok", [QuotaBucket("5h", 90, at + dt.timedelta(hours=3))], observed_at=at, live=True)
            return AgentQuota(aid, "unknown")

        fake_layout = type("Layout", (), {"real": root, "work": root, "data": {"out": {"home": "_out"}}})()
        args = type("A", (), {"config": str(cfg_path), "out": str(out), "all": False, "events": 15})()
        buf = io.StringIO()
        with (patch.object(ai_watch, "LAYOUT", fake_layout),
              patch.object(ai_watch, "Watcher", lambda *a, **kw: Watcher(*a, now=lambda: now, home=d, **kw)),
              patch.object(QuotaReader, "read", fake_quota),
              patch.object(QuotaReader, "read_live", fake_quota),
              redirect_stdout(buf)):
            rc = ai_watch.cmd_status(args)
        out_text = buf.getvalue()
        lines = {line.split(" | ", 1)[0]: line for line in out_text.splitlines() if " | " in line}
        t.eq(rc, 0, "cmd_status with configured dispatcher exits cleanly")
        t.ok("AI Watch: OFF" in out_text, "cmd_status reports watcher OFF state", out_text)
        t.ok("OFF, disabled" in lines.get("codex", "") and "tier fit none" in lines.get("codex", ""),
             "cmd_status honors --out provider_disabled switch for codex", lines.get("codex", out_text))
        t.ok("ON, limited until" in lines.get("gemini", "") and "tier fit none" in lines.get("gemini", ""),
             "cmd_status reads --out state.json limit for gemini", lines.get("gemini", out_text))
        claude_line = lines.get("claude", "")
        t.ok(claude_line.startswith("claude | ON | ") and "limited" not in claude_line
             and "slots 1/" in claude_line and "tier fit " in claude_line
             and "tier fit none" not in claude_line and "tier fit unknown" not in claude_line,
             "cmd_status reconciles fresh claude quota and reports live slot and tier fit", claude_line or out_text)
        t.eq(state_path.read_bytes(), state_before, "cmd_status does not modify --out state.json")
        t.eq((out / "events.log").exists(), False, "cmd_status stays read-only and does not write events.log")


def _check_worktree_end_to_end(t, ai_watch, Watcher, LeaseDispatcher, AgentRegistry, AgentPinger, ResetClock, L, HL, cfg, now):
    from limitwatch.quota import AgentQuota, QuotaBucket
    """Round 2: one watcher per repo in main worktree, cross-branch/worktree discovery, per-branch worktree exec, never main."""
    from limitwatch.worktrees import main_worktree, worktree_for_branch

    tmp = Path(tempfile.mkdtemp(prefix="qc_wt_e2e_"))
    origin = tmp / "origin.git"
    main_repo = tmp / "main_repo"
    wt_a = tmp / "wt_task_a"
    try:
        subprocess.run(["git", "init", "--bare", str(origin)], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        subprocess.run(["git", "clone", str(origin), str(main_repo)], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        _git(main_repo, "config", "user.email", "qc@example.com")
        _git(main_repo, "config", "user.name", "QC")
        _git(main_repo, "checkout", "-b", "main")
        (main_repo / "handoff" / "tasks").mkdir(parents=True)
        (main_repo / "config").mkdir(parents=True)
        (main_repo / "config" / "ai_agents.json").write_text(json.dumps(F.agents_any_work()), encoding="utf-8")
        shutil.copyfile(F.CODE / "config" / "ai_watch.json", main_repo / "config" / "ai_watch.json")
        # Task with Branch: main — watcher must refuse to run any job on main
        (main_repo / "handoff" / "tasks" / "task-main.md").write_text(
            BASE_TASK.replace("Branch: claude/demo", "Branch: main").format(
                owner="", lease="", status="doing", queue="auto", tier="simple", updated=L.stamp(now)),
            encoding="utf-8",
        )
        _git(main_repo, "add", ".")
        _git(main_repo, "commit", "-m", "init main")
        _git(main_repo, "push", "-u", "origin", "main")
        main_head_before = _git(main_repo, "rev-parse", "HEAD")

        # Branch claude/task-b (queued, pushed to origin, NO worktree exists)
        _git(main_repo, "checkout", "-b", "claude/task-b")
        (main_repo / "handoff" / "tasks" / "task-b.md").write_text(
            BASE_TASK.replace("Branch: claude/demo", "Branch: claude/task-b").format(
                owner="", lease="", status="doing", queue="auto", tier="normal", updated=L.stamp(now)),
            encoding="utf-8",
        )
        _git(main_repo, "add", "handoff/tasks/task-b.md")
        _git(main_repo, "commit", "-m", "queue task-b")
        _git(main_repo, "push", "-u", "origin", "claude/task-b")

        # Branch claude/task-lapsed (just-lapsed codex lease, pushed to origin, NO worktree exists)
        _git(main_repo, "checkout", "main")
        _git(main_repo, "checkout", "-b", "claude/task-lapsed")
        (main_repo / "handoff" / "tasks" / "task-lapsed.md").write_text(
            BASE_TASK.replace("Branch: claude/demo", "Branch: claude/task-lapsed").format(
                owner="codex:1", lease=L.stamp(now - dt.timedelta(hours=1)), status="doing",
                queue="", tier="normal", updated=L.stamp(now - dt.timedelta(hours=2))),
            encoding="utf-8",
        )
        _git(main_repo, "add", "handoff/tasks/task-lapsed.md")
        _git(main_repo, "commit", "-m", "lapsed task")
        _git(main_repo, "push", "-u", "origin", "claude/task-lapsed")

        # Branch claude/task-a with an existing linked worktree wt_a (uncommitted queued task)
        _git(main_repo, "checkout", "main")
        _git(main_repo, "branch", "claude/task-a")
        _git(main_repo, "push", "-u", "origin", "claude/task-a")
        _git(main_repo, "worktree", "add", str(wt_a), "claude/task-a")
        (wt_a / "handoff" / "tasks" / "task-a.md").write_text(
            BASE_TASK.replace("Branch: claude/demo", "Branch: claude/task-a").format(
                owner="", lease="", status="doing", queue="auto", tier="simple", updated=L.stamp(now)),
            encoding="utf-8",
        )

        # 1. One watcher per repo: ensure_running from wt_a targets main_repo/_out/ai_watch
        t.eq(main_worktree(wt_a), main_repo.resolve(), "main_worktree resolves linked worktree to main repo")
        starts = []
        t.eq(ai_watch.ensure_running(root=wt_a, start_fn=lambda a: starts.append(a) or True),
             True, "ensure_running from linked worktree starts watcher")
        expected_out = (main_repo / "_out" / "ai_watch").resolve()
        t.eq(Path(starts[0].out).resolve(), expected_out,
             "watcher out/pid/state live under main worktree even when started from linked worktree")
        expected_out.mkdir(parents=True, exist_ok=True)
        (expected_out / "watcher.pid").write_text(str(os.getpid()), encoding="utf-8")
        (expected_out / "state.json").write_text(json.dumps({"marker": "main-watcher"}), encoding="utf-8")
        t.eq(ai_watch.ensure_running(root=main_repo, start_fn=lambda a: starts.append(a) or True),
             True, "ensure_running from main sees watcher started by linked worktree")
        t.eq(len(starts), 1, "only one watcher per repository across all worktrees")
        t.eq(HL.load_watch_state(wt_a).get("marker"), "main-watcher",
             "linked worktree reads watcher state from main worktree")

        # 2 & 3. Watcher/dispatcher sees tasks across all branches & worktrees, runs each in its branch worktree, never main
        state = {
            "availability": {
                "codex": {"status": "unavailable", "unavailable_until": (now + dt.timedelta(hours=3)).astimezone(UTC).isoformat()},
                "claude": {"status": "available", "unavailable_until": None},
                "gemini": {"status": "available", "unavailable_until": None},
            },
            "limited": {},
            "auto_jobs": {},
            "reassigned": {},
            "status_asked": {},
            "failover": {},
        }
        reg = AgentRegistry(dict(cfg, agents={
            k: dict(v, max_parallel=3) for k, v in cfg["agents"].items()
        }))
        pinger = AgentPinger(reg, ResetClock({}), main_repo, state, now=lambda: now)
        launched = []
        events = []

        def fake_popen(argv, **kw):
            p = FakeProc(alive=True)
            launched.append({"argv": list(argv), "cwd": kw.get("cwd", ""), "proc": p})
            return p

        class FullQuota:
            def read_all(self, at):
                return {aid: AgentQuota(aid, status="ok", buckets=[QuotaBucket("5h", 90)], observed_at=at) for aid in reg.agents}

        disp = LeaseDispatcher(reg, pinger, wt_a, state, now=lambda: now, quota_reader=FullQuota(),
                               popen_fn=fake_popen, event_fn=events.append,
                               pid_alive_fn=lambda pid: any(x["proc"].pid == pid and x["proc"]._alive for x in launched))
        t.eq(disp.repo_root.resolve(), main_repo.resolve(),
             "LeaseDispatcher anchors repo_root at main worktree even when constructed from linked worktree")

        wcfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
        wcfg["providers"] = {"codex": {"auto_resume": False, "sources": [], "limit_patterns": [], "long_patterns": []}}
        w = Watcher(wcfg, expected_out, main_repo, now=lambda: now, home=str(tmp), dispatcher=disp)
        t.eq(w.has_active_work(now), True, "watcher sees queued work on other branches/worktrees")

        # Expiry is not proof that the old worker has stopped.
        tick_acts = disp.tick(now)
        t.ok(("reassign", "task-lapsed") not in tick_acts and not launched,
             "expired owned task waits without stop proof", str(tick_acts))
        # Exercise worktree creation using a simulated trusted proof source.
        disp.owner_stopped = lambda *args: True
        tick_acts = disp.tick(now)
        t.ok(("reassign", "task-lapsed") in tick_acts,
             "watcher sees and reassigns just-lapsed task from branch without existing worktree", str(tick_acts))
        wt_lapsed = worktree_for_branch(main_repo, "claude/task-lapsed")
        t.ok(wt_lapsed is not None and wt_lapsed.resolve() != main_repo.resolve(),
             "created dedicated worktree for just-lapsed task branch", str(wt_lapsed))
        t.eq(Path(launched[-1]["cwd"]).resolve(), wt_lapsed.resolve(),
             "reassigned job runs inside its branch worktree")

        # auto_dispatch() runs task-a in existing wt_a, creates worktree for task-b, and refuses task-main
        auto_acts = disp.auto_dispatch(now)
        names = [a[1] for a in auto_acts]
        t.ok("task-a" in names and "task-b" in names and "task-main" not in names,
             "auto_dispatch runs queued tasks from worktree and branch, refuses main", str(auto_acts))
        t.ok(any("SKIP_MAIN task-main" in e for e in events),
             "refusal to run on main is logged as SKIP_MAIN", str(events))

        wt_b = worktree_for_branch(main_repo, "claude/task-b")
        t.ok(wt_b is not None and wt_b.resolve() != main_repo.resolve(),
             "created dedicated worktree for queued branch task-b", str(wt_b))
        t.eq(Path(state["auto_jobs"]["task-a"]["cwd"]).resolve(), wt_a.resolve(),
             "task-a runs in its existing worktree")
        t.eq(Path(state["auto_jobs"]["task-b"]["cwd"]).resolve(), wt_b.resolve(),
             "task-b runs in its newly created worktree")
        t.ok(all(Path(j["cwd"]).resolve() != main_repo.resolve() for j in launched),
             "no job ever ran in the main worktree", str([j["cwd"] for j in launched]))
        t.eq(_git(main_repo, "rev-parse", "HEAD"), main_head_before,
             "main branch received zero commits from watcher claims")
        t.ok(all(Path(j["log"]).resolve().parent == (main_repo / ".local" / "ai_watch").resolve()
                 for j in state["auto_jobs"].values()),
             "job logs stay under the main worktree")

        # Queued work whose branch nobody made yet starts on a fresh branch from main; work that has
        # commits but lost its branch must not be restarted from nothing.
        def queued(name, commit, queue="auto", when=now):
            return (BASE_TASK.replace("Branch: claude/demo", "Branch: claude/" + name)
                    .replace("Last commit: aaaa1111", "Last commit: " + commit).format(
                        owner="", lease="", status="doing", queue=queue, tier="normal", updated=L.stamp(when)))
        new_file = main_repo / "handoff" / "tasks" / "task-new.md"
        # main already holds an older text: the queued one must win
        new_file.write_text(queued("task-new", "", queue="", when=now - dt.timedelta(minutes=5)).replace("Demo goal", "OLD GOAL"), encoding="utf-8")
        _git(main_repo, "add", "handoff/tasks/task-new.md")
        _git(main_repo, "commit", "-m", "older task text")
        _git(main_repo, "push", "origin", "main")
        main_pushed = _git(main_repo, "rev-parse", "HEAD")
        new_file.write_text(queued("task-new", ""), encoding="utf-8")
        (new_file.parent / "task-lost.md").write_text(queued("task-lost", "aaaa1111"), encoding="utf-8")
        looked = L.Task("task-new", new_file.read_text(encoding="utf-8"))
        t.eq(disp._resolve_task_target(looked, {"text": looked.text})[0], None,
             "only looking at a queued task (pause, brief, dry run) finds no worktree")
        t.eq(_git(main_repo, "branch", "--list", "claude/task-new"), "", "only looking makes no branch")
        disp.auto_dispatch(now)
        wt_new = worktree_for_branch(main_repo, "claude/task-new")
        t.ok(wt_new is not None and "task-new" in state["auto_jobs"],
             "queued task without a branch gets one and starts", str(events[-4:]))
        t.eq(_git(main_repo, "ls-remote", "--heads", "origin", "claude/task-new").split("\t")[-1],
             "refs/heads/claude/task-new", "the new branch is pushed under its own name")
        t.eq(_git(main_repo, "ls-remote", "--heads", "origin", "main").split("\t")[0], main_pushed,
             "the new branch never pushes to main")
        started = (Path(wt_new) / "handoff" / "tasks" / "task-new.md").read_text(encoding="utf-8")
        t.ok("Demo goal" in started and "OLD GOAL" not in started,
             "the new branch holds the queued task text, not main's older copy", started[:300])
        t.ok(worktree_for_branch(main_repo, "claude/task-lost") is None and "task-lost" not in state["auto_jobs"]
             and any("WORKTREE_ERROR task-lost" in e for e in events),
             "a task with commits but no branch is reported, not restarted", str(events[-4:]))
        same = {n: c for n, _, c in disp.discover_tasks(now)}
        t.ok(not same["task-new"].get("unsure"), "queued and claimed in the same minute is not a conflict",
             str(same["task-new"].get("unsure")))
        waiting = {"text": queued("task-new", ""), "source": "main", "branch": "main"}
        mine = {"text": waiting["text"].replace("Owner: ", "Owner: claude:1"), "source": "own", "branch": "claude/task-new"}
        t.eq(HL.resolve_copy("task-new", [waiting, mine]), (mine, ""), "the claim on the task's own branch wins the same minute")
        t.ok(HL.resolve_copy("task-new", [waiting, dict(mine, branch="claude/other")])[1],
             "a claim on another branch in the same minute stays a conflict")
        t.ok(HL.resolve_copy("task-new", [dict(waiting, text=waiting["text"].replace("Queue: auto", "Queue: paused")), mine])[1],
             "a pause in the same minute stays a conflict")

        def no_start(name):
            return (_git(main_repo, "branch", "--list", "claude/" + name) == ""
                    and worktree_for_branch(main_repo, "claude/" + name) is None)
        import handoff
        old_h = (handoff.ROOT, handoff.TASKS, handoff._ensure_watcher)
        handoff.ROOT, handoff.TASKS, handoff._ensure_watcher = main_repo, new_file.parent, lambda root: True
        try:
            real = L.stamp(dt.datetime.now().astimezone())

            class RealQuota:
                def read(self, aid, when=None):
                    at = when or dt.datetime.now().astimezone()
                    return AgentQuota(aid, "ok", [QuotaBucket("5h", 90, at + dt.timedelta(hours=1))], observed_at=at)

            fake_quota = RealQuota()

            def send(*argv, quota=fake_quota):
                out = io.StringIO()
                try:
                    with redirect_stdout(out):
                        handoff.send_cmd(list(argv), popen_fn=fake_popen, quota_reader=quota)
                except SystemExit as exc:
                    return out.getvalue() + str(exc)
                return out.getvalue()
            send_file = new_file.parent / "task-send.md"
            send_file.write_text(queued("task-send", "").replace(L.stamp(now), real), encoding="utf-8")
            before = len(launched)
            out = send("task-send", "--tier", "normal", "--dry-run")
            t.ok("chosen" in out and no_start("task-send"), "send --dry-run makes no branch", out)
            out = send("task-send", "--tier", "normal", "--agent", "nobody")
            t.ok("unknown agent" in out and no_start("task-send"), "a refused send makes no branch", out)

            _git(main_repo, "config", "remote.origin.pushurl", str(tmp / "no-such-remote.git"))
            out = send("task-send", "--tier", "normal")
            _git(main_repo, "config", "--unset", "remote.origin.pushurl")
            t.ok("push refused" in out and no_start("task-send") and len(launched) == before,
                 "a first claim that cannot be pushed leaves no branch behind", out)
            early = new_file.parent / "task-early-reset.md"
            early.write_text(queued(early.stem, "").replace(L.stamp(now), real), encoding="utf-8")
            observed = dt.datetime.now(UTC)
            marked = observed - dt.timedelta(minutes=2)
            reset = (observed + dt.timedelta(hours=5)).isoformat()
            available = {aid: {"status": "unavailable", "unavailable_until": reset, "last_ping": marked.isoformat()}
                         for aid in reg.ids()}
            state_file = main_repo / "_out" / "ai_watch" / "state.json"
            state_file.parent.mkdir(parents=True, exist_ok=True)
            state_file.write_text(json.dumps({"limited": dict.fromkeys(reg.ids(), reset),
                                              "availability": available,
                                              "limit_observed_at": dict.fromkeys(reg.ids(), marked.isoformat())}), encoding="utf-8")

            class OldQuota(RealQuota):
                def read(self, aid, when=None):
                    q = super().read(aid, when)
                    q.observed_at = marked - dt.timedelta(seconds=1)
                    return q

            for aid in reg.ids():
                old = send(early.stem, "--agent", aid, "--dry-run", quota=OldQuota())
                t.ok("skipped %s: limited until" % aid in old and no_start(early.stem),
                     "a pre-limit reading cannot release " + aid, old)
                new = send(early.stem, "--agent", aid, "--dry-run")
                t.ok("chosen" in new and "skipped" not in new, "send chooses %s after its early reset" % aid, new)
            ais = HL.ai_statuses(main_repo, observed, quota_reader=RealQuota())
            t.ok(all(any(line.startswith(aid + " | ON |") for line in ais) for aid in reg.ids()),
                 "board recognizes early recovery for all four providers", str(ais))

            from limitwatch import quota as quota_module
            from limitwatch.quota import QuotaReader

            rollout = main_repo / ".codex" / "sessions" / "rollout-limited.jsonl"
            rollout.parent.mkdir(parents=True)
            reset_epoch = dt.datetime.fromisoformat(reset).timestamp()
            rollout.write_text(json.dumps({"timestamp": marked.isoformat(), "payload": {"rate_limits": {
                "primary": {"used_percent": 100, "resets_at": reset_epoch},
                "secondary": {"used_percent": 10},
            }}}) + "\n", encoding="utf-8")
            result = {"rateLimits": {"primary": {"usedPercent": 20, "resetsAt": reset_epoch},
                                     "secondary": {"usedPercent": 10}}}
            rpc_up = True

            def real_reader(registry, **kwargs):
                return QuotaReader(registry, home=main_repo, run_fn=lambda *_: (1, "", "fixture"),
                                   rpc_fn=lambda *_: result if rpc_up else None, **kwargs)

            saved_state = state_file.read_text(encoding="utf-8")
            state_after = json.loads(saved_state)
            pinger_after = AgentPinger(reg, None, main_repo, state_after)
            recovered_at = observed - dt.timedelta(minutes=1)
            recovered = real_reader(reg).read_live("codex", recovered_at)
            t.ok(pinger_after.reconcile_quota("codex", recovered, recovered_at), "persist the early Codex recovery", "")
            state_file.write_text(json.dumps(state_after), encoding="utf-8")
            with patch.object(quota_module, "QuotaReader", real_reader), patch.object(HL, "QuotaReader", real_reader):
                out = send(early.stem, "--agent", "codex", "--dry-run", quota=None)
                t.ok("chosen" in out and "skipped" not in out, "cold send probes live Codex quota after recovery", out)
                ais = HL.ai_statuses(main_repo, observed)
                t.ok(any(line.startswith("codex | ON | 5h 80% left") for line in ais),
                     "cold board shows live Codex quota after recovery", str(ais))
                rpc_up = False
                out = send(early.stem, "--agent", "codex", "--dry-run", quota=None)
                t.ok("chosen" in out and "skipped" not in out,
                     "cold send accepts the saved recovery during a Codex RPC outage", out)
                rpc_up = True
            state_file.write_text(saved_state, encoding="utf-8")
            before = len(launched)
            out = send(early.stem, "--agent", "codex", quota=real_reader(reg))
            t.ok("sent task-early-reset -> codex" in out and len(launched) == before + 1,
                 "send starts the waiting work before the announced reset with no watcher", out)
            inbox_item = main_repo / ".local" / "ai_watch" / "inbox" / (early.stem + ".json")
            t.ok(inbox_item.is_file(), "the stopped-watcher launch records a receipt", str(inbox_item))
            if inbox_item.is_file():
                receipt = json.loads(inbox_item.read_text(encoding="utf-8"))
                proof = receipt.get("quota_recovery")
                t.ok(bool(proof), "send hands the limit recovery proof to the next watcher", str(bool(proof)))
                if proof:
                    watch_state = json.loads(state_file.read_text(encoding="utf-8"))
                    adopted = AgentPinger(reg, None, main_repo, watch_state)
                    watch_state["limit_observed_at"]["codex"] = observed.isoformat()
                    adopted.adopt_recovery("codex", proof)
                    t.ok(not adopted.is_available("codex", observed), "receipt cannot clear a newer limit", repr(proof))
                    watch_state["limit_observed_at"]["codex"] = marked.isoformat()
                    adopted.adopt_recovery("codex", proof)
                    t.ok(adopted.is_available("codex", observed), "the next watcher can apply the send's recovery", repr(proof))

            before = len(launched)
            out = send("task-send", "--tier", "normal")
            t.ok("sent task-send" in out and not no_start("task-send") and len(launched) == before + 1,
                 "the next send starts it on its new branch", out)

            # written in the main folder: `handoff.py new` can only say Branch: main (2026-12-24)
            on_main = new_file.parent / "task-main.md"
            on_main.write_text(L.set_field(L.set_field(queued("task-main", "").replace(L.stamp(now), real),
                                                       "Branch", "main"), "Queue", ""), encoding="utf-8")
            before = len(launched)
            out = send("task-main", "--tier", "normal")
            t.ok("no branch found" in out and len(launched) == before, "send never starts an AI in the main folder", out)
            on_main_dry = send("task-main", "--tier", "normal", "--dry-run")
            t.ok("no branch found" in on_main_dry, "send --dry-run says the same", on_main_dry)
            with redirect_stdout(io.StringIO()):
                handoff.cmd_queue("task-main", "normal")
            t.eq(L.Task("task-main", on_main.read_text(encoding="utf-8")).branch, "claude/task-main",
                 "queue gives a task from the main folder a branch of its own")
            t.ok(no_start("task-main"), "queue only writes the name; the branch is made when the work starts")
            out = send("task-main", "--tier", "normal")
            t.ok("sent task-main" in out and not no_start("task-main"), "it starts on its own branch", out)
            again = new_file.parent / "task-send.md"
            again.write_text(L.set_field(queued("task-send", "").replace(L.stamp(now), real), "Branch", "main"), encoding="utf-8")
            try:
                handoff.cmd_queue("task-send", "normal")
                out = "queued"
            except SystemExit as exc:
                out = str(exc)
            t.ok("already exists" in out, "queue never takes over a branch that exists", out)
            again.unlink()

            def made_in_main(name, commit="", owner="", folder=new_file.parent):
                file = folder / (name + ".md")
                body = L.set_field(queued(name, commit).replace(L.stamp(now), real), "Branch", "main")
                file.write_text(L.set_field(L.set_field(body, "Queue", ""), "Owner", owner), encoding="utf-8")
                return file

            def refusal(call):
                try:
                    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                        call()
                except SystemExit as exc:
                    return str(exc)
                return ""
            started = made_in_main("task-begun", commit="aaaa1111")
            before = started.read_text(encoding="utf-8")
            out = refusal(lambda: handoff.cmd_queue("task-begun", "normal"))
            t.ok("work has started" in out and started.read_text(encoding="utf-8") == before,
                 "queue asks for the real branch of started work and changes nothing", out)
            started.unlink()
            for empty in ("", "-"):
                loose = made_in_main("task-loose", commit="aaaa1111")
                loose.write_text(L.set_field(loose.read_text(encoding="utf-8"), "Branch", empty), encoding="utf-8")
                out = refusal(lambda: handoff.cmd_queue("task-loose", "normal"))
                outs = [send("task-loose", "--tier", "normal"), send("task-loose", "--tier", "normal", "--dry-run")]
                t.ok("work has started" in out and all("no branch found" in o for o in outs),
                     "started work with Branch: %r is never queued or sent on main" % empty, str([out] + outs))
                loose.unlink()
            gone = made_in_main("task-gone", commit="aaaa1111")
            gone.write_text(L.set_field(gone.read_text(encoding="utf-8"), "Branch", "claude/task-gone"), encoding="utf-8")
            before = len(launched)
            out = send("task-gone", "--tier", "normal")
            t.ok("no branch found" in out and len(launched) == before, "work whose branch is gone never starts on main", out)
            gone.unlink()
            busy = made_in_main("task-busy", owner="claude:1")
            until = L.stamp(dt.datetime.now().astimezone() + dt.timedelta(hours=1))
            busy.write_text(L.set_field(busy.read_text(encoding="utf-8"), "Lease-until", until), encoding="utf-8")
            out = send("task-busy", "--tier", "normal")
            t.ok("no branch found" in out and "waiting:" not in out, "no order waits for a held task that says main", out)
            busy.unlink()
            far = made_in_main("task-far")
            _git(main_repo, "push", "origin", "HEAD:refs/heads/claude/task-far")
            _git(main_repo, "update-ref", "-d", "refs/remotes/origin/claude/task-far")
            out = refusal(lambda: handoff.cmd_queue("task-far", "normal"))
            t.ok("already exists" in out, "queue sees a branch that another PC pushed and this one never fetched", out)
            far.unlink()

            class NoQuota:
                def read(self, aid, when=None):
                    at = when or dt.datetime.now().astimezone()
                    return AgentQuota(aid, "ok", [QuotaBucket("5h", 0, at + dt.timedelta(hours=1))], observed_at=at)
            full = made_in_main("task-full")
            out = refusal(lambda: handoff.send_cmd(["task-full", "--tier", "normal"], popen_fn=fake_popen, quota_reader=NoQuota()))
            got = L.Task("task-full", full.read_text(encoding="utf-8"))
            t.eq((out, got.branch, got.f.get("Queue")), ("", "claude/task-full", "auto"),
                 "with no free AI, send queues it on a branch of its own")
            full.unlink()
            back = made_in_main("task-back", owner="claude:1")
            refusal(lambda: handoff.yield_cmd(["task-back", "--agent", "claude:1"]))
            got = L.Task("task-back", back.read_text(encoding="utf-8"))
            t.eq((got.owner, got.branch), ("", "claude/task-back"), "work given back before its first commit gets its own branch too")
            back = made_in_main("task-back", commit="aaaa1111", owner="claude:1")
            out = refusal(lambda: handoff.yield_cmd(["task-back", "--agent", "claude:1"]))
            got = L.Task("task-back", back.read_text(encoding="utf-8"))
            t.eq((out, got.owner, got.branch), ("", "", "main"), "started work can always be given back")
            back.unlink()
            other = worktree_for_branch(main_repo, "claude/task-send")
            handoff.ROOT, handoff.TASKS = Path(other), Path(other) / "handoff" / "tasks"
            here = made_in_main("task-here", folder=handoff.TASKS)
            before = len(launched)
            outs = [send("task-here", "--tier", "normal"), send("task-here", "--tier", "normal", "--dry-run")]
            t.ok(all("no branch found" in o for o in outs) and len(launched) == before,
                 "send from another task's folder never starts it on that task's branch, and --dry-run says the same", str(outs))
            text = here.read_text(encoding="utf-8")
            here.write_text(L.set_field(L.set_field(text, "Branch", "claude/task-gone"), "Last commit", "aaaa1111"), encoding="utf-8")
            before = len(launched)
            outs = [send("task-here", "--tier", "normal"), send("task-here", "--tier", "normal", "--dry-run")]
            t.ok(all("no branch found" in o for o in outs) and len(launched) == before,
                 "a task whose named branch is gone is not started on the branch of the folder it is sent from", str(outs))
            here.write_text(text, encoding="utf-8")
            for empty in ("", "-"):
                here.write_text(L.set_field(here.read_text(encoding="utf-8"), "Branch", empty), encoding="utf-8")
                before = len(launched)
                outs = [send("task-here", "--tier", "normal"), send("task-here", "--tier", "normal", "--dry-run")]
                t.ok(all("no branch found" in o for o in outs) and len(launched) == before,
                     "with Branch: %r, send never starts it on the branch of the folder it is sent from" % empty, str(outs))
                refusal(lambda: handoff.cmd_queue("task-here", "normal"))
                t.eq(L.Task("task-here", here.read_text(encoding="utf-8")).branch, "claude/task-send",
                     "with Branch: %r in a task folder, queue names that folder's branch" % empty)
            here.unlink()
            linked = main_repo.parent / "wt-send-log"
            _git(main_repo, "worktree", "add", "-b", "claude/task-send-log", str(linked), "main")
            linked_task = linked / "handoff" / "tasks" / "task-send-log.md"
            linked_task.write_text(queued("task-send-log", "").replace(L.stamp(now), real), encoding="utf-8")
            _git(linked, "add", "handoff/tasks/task-send-log.md")
            _git(linked, "commit", "-m", "queued from linked worktree")
            _git(linked, "push", "-u", "origin", "claude/task-send-log")
            handoff.ROOT, handoff.TASKS = linked, linked_task.parent
            log = main_repo / ".local" / "ai_watch" / "codex-task-send-log.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_bytes(b"earlier attempt\n")
            fixture_path = linked / "config" / "ai_agents.json"
            fixture_original = fixture_path.read_text(encoding="utf-8")
            fixture_cfg = json.loads(fixture_original)
            fixture_cfg["agents"]["codex"]["max_parallel"] = 12
            fixture_path.write_text(json.dumps(fixture_cfg), encoding="utf-8")
            try:
                out = send("task-send-log", "--agent", "codex", "--tier", "normal")
            finally:
                fixture_path.write_text(fixture_original, encoding="utf-8")
            inbox = log.parent / "inbox" / "task-send-log.json"
            job = json.loads(inbox.read_text(encoding="utf-8")) if inbox.is_file() else {}
            t.ok("sent task-send-log" in out and Path(job.get("log", "")).resolve() == log.resolve()
                 and job.get("log_offset") == len(b"earlier attempt\n")
                 and any(Path(arg).resolve() == log.resolve() for arg in launched[-1]["argv"] if arg.endswith(".log")),
                 "linked send uses the canonical launch log and captures its prior offset", out)
            handoff.ROOT, handoff.TASKS = main_repo, new_file.parent
            waits = new_file.parent / "task-waits.md"
            text = L.set_field(queued("task-waits", "").replace(L.stamp(now), real), "Waiting-for", "hardware")
            waits.write_text(text, encoding="utf-8")
            out = send("task-waits", "--tier", "normal")
            t.ok("not sent: BLOCKED" in out and no_start("task-waits"), "a claim refused before its commit leaves no branch behind", out)
            out = send("task-waits", "--tier", "normal", "--dry-run")
            t.ok("not sent: BLOCKED" in out and "chosen " not in out, "manual dry run respects an existing wait", out)
            try:
                handoff.cmd_queue("task-waits", "normal")
            except SystemExit as exc:
                t.contains(str(exc), "not queued: BLOCKED", "manual queue respects an existing wait")
            else:
                t.ok(False, "manual queue respects an existing wait")
            waits.unlink()
            cloud = new_file.parent / "task-cloud.md"
            cloud.write_text(queued("task-cloud", "").replace(L.stamp(now), real), encoding="utf-8")
            _git(main_repo, "add", "handoff/tasks/task-cloud.md")
            _git(main_repo, "commit", "-m", "queued on another PC", "--only", "--", "handoff/tasks/task-cloud.md")
            _git(main_repo, "push", "origin", "HEAD:main")
            _git(main_repo, "reset", "--soft", "HEAD~1")
            _git(main_repo, "rm", "-q", "-f", "--cached", "handoff/tasks/task-cloud.md")
            cloud.unlink()
            out = send("task-cloud", "--tier", "normal")
            t.ok("sent task-cloud" in out and not no_start("task-cloud"), "queued work that is only on origin/main can be sent", out)
            pause_file = new_file.parent / "task-pause.md"
            pause_file.write_text(queued("task-pause", "").replace(L.stamp(now), real), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                handoff.cmd_pause("task-pause")
            t.ok("Queue: paused" in pause_file.read_text(encoding="utf-8") and no_start("task-pause"),
                 "a queued task without a branch can be paused")
        finally:
            handoff.ROOT, handoff.TASKS, handoff._ensure_watcher = old_h
    finally:
        # Remove linked worktrees before rmtree so Windows git handles release cleanly
        try:
            subprocess.run(["git", "worktree", "prune"], cwd=str(main_repo), capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception:
            pass
        shutil.rmtree(tmp, ignore_errors=True)
