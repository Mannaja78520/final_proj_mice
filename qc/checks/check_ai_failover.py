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
from contextlib import redirect_stdout
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "AI quota readers, tier prefer, failover cooldown, handoff yield, and watcher auto start/stop"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
BKK = dt.timezone(dt.timedelta(hours=7))
UTC = dt.timezone.utc

BASE_TASK = (
    "# demo\n\nOwner: {owner}\nConversation: \nLease-until: {lease}\nStatus: {status}\n"
    "Queue: {queue}\nTier: {tier}\nUpdated: {updated}\nBranch: main\nLast commit: aaaa1111\n\n"
    "## Next\n1. finish work\n"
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
    p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, check=True)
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
    cfg = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
    reg = AgentRegistry(cfg)

    _check_quota_readers(t, reg, QuotaReader, now)
    _check_failover_and_dispatch(t, cfg, AgentRegistry, AgentPinger, FailoverPolicy, LeaseDispatcher, ResetClock, AgentQuota, QuotaBucket, now)
    _check_old_tasks_stay_asleep(t, LeaseDispatcher, AgentRegistry, L, cfg, now)
    _check_board_send_yield_and_autostart(t, ai_watch, handoff, L, HL, cfg, AgentQuota, QuotaBucket, now)
    _check_watcher_autostop(t, ai_watch, Watcher, L, cfg, now)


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

        def fake_run(argv, timeout):
            return 0, agy_json, ""

        qr = QuotaReader(reg, run_fn=fake_run, home=home, now=lambda: now)
        gq = qr.read("gemini", now)
        t.ok(gq.status == "ok" and round(gq.min_left_percent(now)) == 89,
             "agy_usage parses Gemini Models quota", gq.format_summary(now))
        t.ok("Claude and GPT models" in gq.extra_pools and any("50%" in x for x in gq.format_extra_pools(now)),
             "agy_usage also captures Antigravity Claude/GPT pool", str(gq.format_extra_pools(now)))

        cq = qr.read("codex", now)
        t.ok(cq.status == "ok" and round(cq.min_left_percent(now)) == 2 and cq.is_low(reg.min_left_percent, now),
             "codex_rollout skips null premium record and flags 2% left as low", cq.format_summary(now))
        t.ok("age 5m" in cq.format_summary(now) and "reset " in cq.format_summary(now),
             "codex quota summary includes local reset time and age", cq.format_summary(now))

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
    reg = AgentRegistry(json.loads(json.dumps(cfg)))
    t.eq(reg.prefer_order("normal")[0], "codex", "normal tier prefers codex first")
    t.eq(reg.prefer_order("hard")[0], "claude", "hard tier prefers claude first")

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
                               git_fn=fake_git, quota_reader=FakeQR({"codex": 2, "claude": 75, "gemini": 90}),
                               failover=fo)
        got = disp.auto_dispatch(now)
        t.eq(got, [("auto_dispatch", "t-norm", "claude", "normal")],
             "auto_dispatch skips low-quota codex, picks next in normal prefer order, ignores unqueued")

        # Transient error: retry same AI (bounded)
        log_path = Path(state["auto_jobs"]["t-norm"]["log"])
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text("503 temporarily unavailable\n", encoding="utf-8")
        procs[-1][1]._alive = False
        procs[-1][1]._rc = 1
        got2 = disp.check_auto_jobs(now + dt.timedelta(minutes=1))
        t.eq(got2, [("retry", "t-norm", "claude", "normal")], "transient error retries the same AI")

        # Limit hit: moves immediately to next AI of the same tier (gemini; codex still low)
        log_path = Path(state["auto_jobs"]["t-norm"]["log"])
        log_path.write_text("You hit your usage limit. Resets in 2 hours.\n", encoding="utf-8")
        procs[-1][1]._alive = False
        procs[-1][1]._rc = 1
        got3 = disp.check_auto_jobs(now + dt.timedelta(minutes=2), quotas=disp.quota_reader.read_all(now))
        t.eq(got3, [("failover", "t-norm", "gemini", "normal")], "limit hit moves task to next AI of same tier")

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
    try:
        subprocess.run(["git", "init", "--bare", str(origin)], capture_output=True, check=True)
        subprocess.run(["git", "clone", str(origin), str(repo)], capture_output=True, check=True)
        _git(repo, "config", "user.email", "qc@example.com")
        _git(repo, "config", "user.name", "QC")
        _git(repo, "checkout", "-b", "main")
        (repo / "handoff" / "tasks").mkdir(parents=True)
        (repo / "config").mkdir(parents=True)
        shutil.copyfile(F.CODE / "config" / "ai_agents.json", repo / "config" / "ai_agents.json")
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
                return AgentQuota(aid, "ok", [QuotaBucket("5h", left, now + dt.timedelta(hours=1))], observed_at=now)

        ais = HL.ai_statuses(repo, now, quota_reader=FakeQR())
        t.ok(any("gemini | paused until" in line and "3 failures in a row" in line for line in ais),
             "board shows paused AI and cooldown reason", str(ais))
        t.ok(any("codex |" in line and "2%" in line and "[LOW" in line for line in ais),
             "board shows low quota percent and reset time", str(ais))

        rendered = HL.render({
            "now": now, "repos": [], "fetch_error": "", "github_error": "", "github": {},
            "copies": {"work1": [{"text": ytext, "source": "checkout repo", "branch": ""}]},
            "unpushed": [], "ais": ais,
        })
        t.ok("== QUEUED" in rendered and "reason: low quota" in rendered,
             "board lists queued unfinished tasks with reason", rendered)

        # send --dry-run skips low-quota codex for normal tier and chooses claude
        buf = io.StringIO()
        with redirect_stdout(buf):
            handoff.send_cmd(["work1", "--tier", "normal", "--dry-run"], quota_reader=FakeQR())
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

        # Queued task -> active
        tfile.write_text(BASE_TASK.format(owner="", lease="", status="doing", queue="auto",
                                          tier="simple", updated=L.stamp(now)), encoding="utf-8")
        t.eq(w.has_active_work(now), True, "queued task counts as active work")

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
