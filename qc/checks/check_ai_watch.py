"""The AI usage-limit watcher resumes, waits and hands off exactly as asked.

User 2026-10-29: when Codex, Gemini or Claude hits a usage limit, read the
reset time from its own message and send the continue command 1 minute after
the reset (Claude resumes by itself); a weekly limit, or a reset more than 7
hours away, hands the unfinished work to Codex or Gemini through HANDOFF.md and
handoff/tasks, round after round until the task files say done.

Held here on fakes in a temp home (the same file formats as the real PC,
samples copied 2026-10-29 from ~/.codex/sessions and ~/.claude/projects):
- the desktop launcher finds the watcher after the code -> mice_system rename;
- on/off by hand (user 2026-10-29, later: a logon start wastes RAM and heat
  while gaming): install only puts the ON / OFF shortcuts on the desktop,
  removes the old logon entry and starts nothing; start runs ONE watcher at a
  low priority, stop turns it OFF within seconds; the loop wakes at a due
  resume instead of polling fast;
- the reset time of every real wording (Codex "try again at 3:26 AM", Claude
  "resets 11:50am (Asia/Bangkok)" and "resets Nov 3, 9am", Gemini "retry in
  1h2m3.5s") is read right, without tzdata (the PC has none);
- a Codex limit becomes ONE resume of that session, not before reset + 60 s;
- a limit someone already resumed by hand (its log grew) is skipped;
- a short Claude limit does nothing; a quoted limit inside a tool result is no limit;
- a Claude weekly limit starts Codex on the task files the session named, the
  prompt points at HANDOFF.md, and a second round runs until "Status: done";
- with Codex itself limited, the handoff goes to Gemini 4 Argon instead (then regular Gemini, small steps: check_ai_fallback);
- a limit older than the history window is ignored.
"""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "AI usage-limit watcher: reset times, resume at reset + 1 min, weekly -> handoff"

sys.path.insert(0, str(F.CODE / "tools"))

BKK = dt.timezone(dt.timedelta(hours=7))
WORKER = r'''
import pathlib, re, sys
mode, cwd, session, marks = sys.argv[1:5]
text = sys.stdin.read()
open(pathlib.Path(marks, "%s-%s.txt" % (mode, session or "new")), "a", encoding="utf-8").write(text)
for name in set(re.findall(r"handoff[/\\]+tasks[/\\]+([\w.-]+\.md)", text)):
    f = pathlib.Path(cwd, "handoff", "tasks", name)
    if f.exists():
        body = f.read_text(encoding="utf-8")
        f.write_text(body + ("\nStatus: done\n" if "progress" in body else "\nprogress\n"), encoding="utf-8")
'''


def _cfg(tmp):
    cfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
    cfg["default_timezone"] = "+07:00"  # the samples were written on the PC (+07)
    (tmp / "worker.py").write_text(WORKER, encoding="utf-8")
    for name, p in cfg["providers"].items():
        if name.startswith("_"):
            continue
        for mode in ("resume", "start"):
            if mode in p:
                p[mode] = {"argv": [sys.executable, str(tmp / "worker.py"), name + "-" + mode, "{cwd}",
                                    "{session}", str(tmp / "marks")], "stdin": "{prompt}"}
    return cfg


def _line(f, row):
    with open(f, "a", encoding="utf-8", newline="") as fh:
        fh.write(json.dumps(row) + "\n")


def _settle(w, clock, t, pred, label):
    for _ in range(100):
        w.tick()
        if pred():
            return True
        time.sleep(0.1)
    t.ok(False, label, "\n".join(w.state["events"][-8:]))
    return False


def _hidden_console(t, ai_watch):
    """A watcher with no console made each child (git, gh, agy) open its own terminal window (user 2026-12-11)."""
    import argparse
    argv, flags = ai_watch.launch_spec(argparse.Namespace(config="c.json", out="o", popup=False))
    t.ok(Path(argv[0]).name.lower() != "pythonw.exe", "the watcher runs a console python, not pythonw", argv[0])
    if os.name == "nt":
        t.ok(bool(flags & 0x08000000) and not flags & 0x00000008,
             "its console is hidden, not detached, so child programs open no window", hex(flags))


def _main_code_start(t, ai_watch):
    """A watcher started from a linked worktree must run the main worktree's script and config (2026-12-23)."""
    import argparse
    from types import SimpleNamespace
    cflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    def git(cwd, *args):
        subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, check=True, creationflags=cflags)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        main_repo, wt, solo, plain = tmp / "main", tmp / "wt", tmp / "solo", tmp / "plain"
        cfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
        cfg["providers"] = {}
        cfg["control"]["auto_start"] = True

        # Main repo + linked worktree, each with its own tools/ai_watch.py and config/ai_watch.json.
        (main_repo / "tools").mkdir(parents=True)
        (main_repo / "config").mkdir(parents=True)
        (main_repo / "tools" / "ai_watch.py").write_text("# main\n", encoding="utf-8")
        (main_repo / "config" / "ai_watch.json").write_text(json.dumps(cfg), encoding="utf-8")
        git(main_repo, "init", "-b", "main")
        git(main_repo, "config", "user.email", "qc@example.com")
        git(main_repo, "config", "user.name", "QC")
        git(main_repo, "add", ".")
        git(main_repo, "commit", "-m", "init")
        git(main_repo, "worktree", "add", "-b", "task", str(wt))
        (wt / "tools" / "ai_watch.py").write_text("# worktree\n", encoding="utf-8")
        wt_cfg = dict(cfg, control=dict(cfg["control"], auto_start=False))
        (wt / "config" / "ai_watch.json").write_text(json.dumps(wt_cfg), encoding="utf-8")

        # Standalone repo (no separate main worktree) and plain folder without tools/ai_watch.py.
        (solo / "tools").mkdir(parents=True)
        (solo / "config").mkdir(parents=True)
        (solo / "tools" / "ai_watch.py").write_text("# solo\n", encoding="utf-8")
        (solo / "config" / "ai_watch.json").write_text(json.dumps(cfg), encoding="utf-8")
        git(solo, "init", "-b", "main")
        plain.mkdir()

        # 1. Worktree start uses main's script and main's config.
        wt_argv, _ = ai_watch.launch_spec(argparse.Namespace(config="c.json", out="o", popup=False), root=wt)
        t.eq(Path(wt_argv[1]).resolve(), (main_repo / "tools" / "ai_watch.py").resolve(),
             "launch_spec from a linked worktree picks main's tools/ai_watch.py")
        starts = []
        t.eq(ai_watch.ensure_running(root=wt, out_dir=tmp / "out_wt",
                                     start_fn=lambda a: starts.append(a) or True),
             True, "ensure_running from a linked worktree uses main's auto_start config")
        t.eq(Path(starts[0].config).resolve(), (main_repo / "config" / "ai_watch.json").resolve(),
             "ensure_running from a linked worktree passes main's config/ai_watch.json")

        # Fake Popen captures cmd_start from a linked worktree without starting the real watcher.
        calls = []
        old_popen, old_pid, old_layout, old_sleep = (
            ai_watch.subprocess.Popen, ai_watch.watcher_pid, ai_watch.LAYOUT, ai_watch.time.sleep,
        )

        def fake_popen(argv, **kw):
            if argv and Path(argv[0]).name.lower() == "git":
                return old_popen(argv, **kw)
            calls.append((list(argv), kw))
            return SimpleNamespace(pid=1)

        ai_watch.subprocess.Popen = fake_popen
        ai_watch.watcher_pid = lambda _w: 1 if calls else 0
        ai_watch.LAYOUT = SimpleNamespace(real=main_repo, work=wt, data={"out": {"home": "_out"}})
        ai_watch.time.sleep = lambda _s: None
        try:
            rc = ai_watch.cmd_start(argparse.Namespace(config=None, out=str(tmp / "out_cmd"), popup=False, if_work=False))
        finally:
            ai_watch.subprocess.Popen, ai_watch.watcher_pid, ai_watch.LAYOUT, ai_watch.time.sleep = (
                old_popen, old_pid, old_layout, old_sleep,
            )
        t.eq(rc, 0, "cmd_start from a linked worktree succeeds with fake Popen")
        t.eq(Path(calls[0][0][1]).resolve(), (main_repo / "tools" / "ai_watch.py").resolve(),
             "cmd_start from a linked worktree runs main's tools/ai_watch.py")
        cfg_idx = calls[0][0].index("--config") + 1
        t.eq(Path(calls[0][0][cfg_idx]).resolve(), (main_repo / "config" / "ai_watch.json").resolve(),
             "cmd_start from a linked worktree passes main's config/ai_watch.json")

        # 2. Main start uses main's script.
        main_argv, _ = ai_watch.launch_spec(argparse.Namespace(config="c.json", out="o", popup=False), root=main_repo)
        t.eq(Path(main_argv[1]).resolve(), (main_repo / "tools" / "ai_watch.py").resolve(),
             "launch_spec from main picks main's tools/ai_watch.py")

        # 3. No main worktree: standalone repo uses its own copy; plain folder falls back to ai_watch.__file__.
        solo_argv, _ = ai_watch.launch_spec(argparse.Namespace(config="c.json", out="o", popup=False), root=solo)
        t.eq(Path(solo_argv[1]).resolve(), (solo / "tools" / "ai_watch.py").resolve(),
             "launch_spec in a standalone checkout picks its own tools/ai_watch.py")
        plain_argv, _ = ai_watch.launch_spec(argparse.Namespace(config="c.json", out="o", popup=False), root=plain)
        t.eq(Path(plain_argv[1]).resolve(), Path(ai_watch.__file__).resolve(),
             "launch_spec with no main worktree and no local script falls back to this copy")


def _on_off(t, ai_watch):
    from limitwatch.watcher import Watcher
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        cfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
        cfg["providers"] = {}  # never read the real ~/.codex or ~/.claude from a check
        cfg["control"]["desktop_dir"] = str(tmp / "desk")
        # The watcher runs at idle priority, so with every QC lane busy one tick can take over the usual
        # 20 s and "stop" then kills it. Wait longer here: the check is about a clean stop, not speed.
        cfg["control"]["stop_wait_seconds"] = 80
        (tmp / "cfg.json").write_text(json.dumps(cfg), encoding="utf-8")
        out = tmp / "out"
        common = ["--config", str(tmp / "cfg.json"), "--out", str(out)]
        old = (ai_watch.LAUNCH_FILE, ai_watch.STARTUP, subprocess.run)
        calls = []

        def spy(argv, *a, **k):
            calls.append(list(argv))
            if argv[0] == "schtasks":  # never touch the PC's real Task Scheduler
                return subprocess.CompletedProcess(argv, 0, "", "")
            return old[2](argv, *a, **k)
        ai_watch.LAUNCH_FILE, ai_watch.STARTUP = tmp / "app" / "launch.py", tmp / "Startup" / "MiceAIWatch.vbs"
        ai_watch.STARTUP.parent.mkdir()
        ai_watch.STARTUP.write_text("old logon entry from PR #105", encoding="utf-8")
        ai_watch.subprocess.run = spy
        try:
            ai_watch.main(common + ["install"])
        finally:
            ai_watch.LAUNCH_FILE, ai_watch.STARTUP, ai_watch.subprocess.run = old
        t.ok(not any("/Create" in c or "ONLOGON" in c for c in calls), "install makes no logon task",
             str([c for c in calls if c[0] == "schtasks"]))
        t.ok(["schtasks", "/Delete", "/TN", ai_watch.TASK, "/F"] in calls
             and not (tmp / "Startup" / "MiceAIWatch.vbs").exists(),
             "install removes the old logon task and Startup entry", str(calls))
        names = [sc["name"] for sc in cfg["control"]["shortcuts"]]
        made = sorted(f.stem for f in (tmp / "desk").iterdir())
        t.ok(made == sorted(names) and {"start", "stop"} <= {sc["action"] for sc in cfg["control"]["shortcuts"]},
             "install puts the ON and OFF shortcuts on the desktop", "made %s want %s" % (made, names))
        t.ok(not (out / "watcher.pid").exists(), "install starts nothing", str(list(out.glob("*"))))
        launch = subprocess.run([sys.executable, str(tmp / "app" / "launch.py")] + common + ["status"],
                                capture_output=True, text=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        t.ok("AI Watch: OFF" in launch.stdout, "a shortcut's words reach the watcher through the launcher",
             launch.stdout[-300:] + launch.stderr[-300:])

        cli = [sys.executable, str(F.CODE / "tools" / "ai_watch.py")] + common
        sh = lambda *a: subprocess.run(cli + list(a), capture_output=True, text=True, timeout=90,
                                       encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        sh("start")
        sh("start")
        w = Watcher(cfg, out, str(tmp))
        pid = ai_watch.watcher_pid(w)
        st = sh("status").stdout
        t.ok(pid and ("AI Watch: ON (pid %d)" % pid) in st, "start turns it ON; status says so", st[:200])
        procs = [l for l in sh("status", "--events", "50").stdout.splitlines() if "WATCHER START" in l]
        t.eq(len(procs), 1, "a second start does not run a second watcher")
        if os.name == "nt":
            import psutil
            pri = psutil.Process(pid).nice() if pid else None
            low = pri in (psutil.IDLE_PRIORITY_CLASS, psutil.BELOW_NORMAL_PRIORITY_CLASS)
        else:
            pri = os.getpriority(os.PRIO_PROCESS, pid) if pid else None
            low = pri is not None and pri >= 10
        t.ok(pid and low, "the watcher runs at a low priority (games come first)", str(pri))
        t0 = time.time()
        off = sh("stop")
        took = time.time() - t0
        st_off = sh("status", "--events", "50").stdout
        stopped = any(line.rstrip().endswith("WATCHER STOP pid=%d" % pid) for line in st_off.splitlines())
        t.ok(off.returncode == 0 and "AI Watch: OFF" in st_off and not ai_watch.pid_alive(pid) and stopped,
             "stop turns it OFF cleanly and the process is gone",
             "%.1f s rc=%d stopped=%s %s" % (took, off.returncode, stopped, off.stdout[-200:]))

        w = Watcher(cfg, out, str(tmp))
        kept = dict(w.state.get("goals", {}))
        goal = dict(repo="r", tasks=[], worker="codex", rounds=1)
        goal["from"] = "claude"
        w.state["goals"] = {"aaa111": dict(goal, id="aaa111", finished="done"), "bbb222": dict(goal, id="bbb222")}
        w.save()
        short, full = sh("status").stdout, sh("status", "--all").stdout
        t.ok("goal bbb222" in short and "goal aaa111" not in short and "1 finished goal(s) hidden" in short
             and "goal aaa111" in full, "status shows open goals; finished ones only with --all", short[-400:])
        w.state["goals"] = kept
        w.save()

        w.state["jobs"] = [{"status": "pending", "due": (w.now() + dt.timedelta(seconds=40)).isoformat()}]
        t.ok(35 < ai_watch.wake_in(w) < 45 and cfg["poll_seconds"] >= 120,
             "a long poll, but the loop wakes when a resume falls due", "%s s, poll %s" % (ai_watch.wake_in(w), cfg["poll_seconds"]))


def _provider_switches(t):
    from limitwatch.agents import AgentRegistry
    from limitwatch.pinger import AgentPinger
    from limitwatch.watcher import Watcher

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cfg = _cfg(root)
        agents = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
        out = root / "_out" / "ai_watch"
        w = Watcher(cfg, out, root, agents_cfg=agents)
        w.registry.set_enabled("gpt", False)
        fresh = AgentRegistry(agents, control_dir=out / "provider_disabled")
        t.ok(not fresh.enabled("codex") and fresh.enabled("gemini"), "provider OFF persists across registries")
        pinger = AgentPinger(fresh, w.clock, root, {})
        t.ok(not pinger.is_available("codex") and pinger.ping("codex") is None,
             "OFF skips availability and direct ping")
        t.ok(not w._free("codex", w.now()), "legacy handoff cannot select OFF provider")
        job = w._job("resume", "codex", cfg["providers"]["codex"]["start"], str(root), "", "test", w.now())
        w.state["jobs"].append(job)
        w._fire_due(w.now())
        t.eq(job["status"], "pending", "legacy pending worker cannot launch while provider OFF")
        w.registry.set_enabled("codex", True)
        t.ok(fresh.enabled("gpt") and w._free("codex", w.now()), "ON restores eligibility without restarting")


def run(t):
    _provider_switches(t)
    from limitwatch.watcher import Watcher
    from limitwatch.reset_time import ResetClock
    from limitwatch import brief
    import handoff_lease as lease

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = Path(d)
        tasks = root / "handoff" / "tasks"
        tasks.mkdir(parents=True)
        ready, blocked, waiting = [tasks / (x + ".md") for x in ("ready", "blocked", "waiting")]
        ready.write_text("Owner: claude\nStatus: doing\n", encoding="utf-8")
        blocked.write_text("Owner: claude\nStatus: blocked\n", encoding="utf-8")
        waiting.write_text("Owner: claude\nStatus: doing\nWaiting-for: person\n", encoding="utf-8")
        transcript = root / "session.log"
        transcript.write_text("handoff/tasks/ready.md handoff/tasks/blocked.md handoff/tasks/waiting.md", encoding="utf-8")
        picked = brief.find_tasks(str(root), "handoff/tasks/*.md", str(transcript), "claude", 24)
        t.eq([Path(p).name for p in picked], ["ready.md"], "handoff excludes tasks waiting for a person")
        transcript.write_text("handoff/tasks/blocked.md", encoding="utf-8")
        t.eq(brief.find_tasks(str(root), "handoff/tasks/*.md", str(transcript), "claude", 24), [],
             "an explicitly blocked task does not fall back to unrelated work")
        # 2026-12-23: a new worktree made every task file "recent"; 17 tasks from October went to Gemini.
        now = dt.datetime.now().astimezone()
        head = "Owner: %s\nUpdated: %s\nStatus: doing\n"
        for name, owner, age in (("old", "claude:x", 60 * 24), ("mine", "claude:x", 1), ("other", "codex:y", 1)):
            (tasks / (name + ".md")).write_text(head % (owner, lease.stamp(now - dt.timedelta(hours=age))), encoding="utf-8")
        (tasks / "iso.md").write_text(head % ("claude", (now - dt.timedelta(hours=2)).isoformat()), encoding="utf-8")
        bkk = now.astimezone(dt.timezone(dt.timedelta(hours=7)))
        (tasks / "hand.md").write_text(head % ("claude", (bkk - dt.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M (Bangkok)")), encoding="utf-8")
        (tasks / "utc.md").write_text(head % ("claude", (now.astimezone(dt.timezone.utc) - dt.timedelta(hours=20)).strftime("%Y-%m-%d %H:%M UTC")), encoding="utf-8")
        (tasks / "nodate.md").write_text(head % ("claude", "-"), encoding="utf-8")
        transcript.write_text("no task named here", encoding="utf-8")
        t.eq(sorted(Path(p).name for p in brief.find_tasks(str(root), "handoff/tasks/*.md", str(transcript), "claude", 24)),
             ["hand.md", "iso.md", "mine.md", "utc.md"], "no task named: only that AI's own tasks, recent by their header, not by file time")
        released = lease.release(blocked.read_text(encoding="utf-8"), dt.datetime.now().astimezone())
        t.eq(lease.fields(released).get("Status"), "blocked", "release preserves a blocked task")

    real = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
    clk = ResetClock(dict(real, default_timezone="+07:00"))
    at = dt.datetime(2026, 10, 29, 3, 22, 51, tzinfo=BKK)
    for text, want in [
            ("You’ve hit your usage limit. ... or try again at 3:26 AM.", dt.datetime(2026, 10, 29, 3, 26, tzinfo=BKK)),
            ("You've hit your session limit · resets 11:50am (Asia/Bangkok)", dt.datetime(2026, 10, 29, 11, 50, tzinfo=BKK)),
            ("You've hit your session limit · resets 1am (Asia/Bangkok)", dt.datetime(2026, 10, 30, 1, 0, tzinfo=BKK)),
            ("or try again at Dec 21st, 2026 1:36 AM.", dt.datetime(2026, 12, 21, 1, 36, tzinfo=BKK)),  # a year must not be read as hour 20 (2026-12-20)
            ("You've hit your weekly limit · resets Nov 3, 9am (Asia/Bangkok)", dt.datetime(2026, 11, 3, 9, 0, tzinfo=BKK)),
            ("RESOURCE_EXHAUSTED: Quota exceeded. Please retry in 1h2m3.5s.", at + dt.timedelta(seconds=3723.5))]:
        got = clk.parse(text, at)
        t.ok(got == want, "reset read from %r" % text[:48], "got %s want %s" % (got, want))
    import ai_watch
    from types import SimpleNamespace
    pc = Path("E:/p")
    lay = SimpleNamespace(data={"pc": {"rename": {"from": "code", "to": "mice_system"}}},
                          real=pc / "code", work=pc / "code" / ".staging" / "ai-watch")
    t.eq(ai_watch.roots(lay), [str(pc / "mice_system"), str(pc / "code"),
                               str(pc / "mice_system" / ".staging" / "ai-watch"), str(lay.work)],
         "the desktop launcher tries the renamed repo, the old name, then the copy (survives rename/merge)")
    _hidden_console(t, ai_watch)
    _main_code_start(t, ai_watch)
    _on_off(t, ai_watch)
    codex = real["providers"]["codex"]["resume"]["argv"]
    t.ok("resume" in codex and "{session}" in codex and "{cwd}" in codex,
         "the real Codex resume command resumes the same session in its folder", " ".join(codex))

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        home, marks, repo = tmp / "home", tmp / "marks", tmp / "repo"
        marks.mkdir()
        (repo / "handoff" / "tasks").mkdir(parents=True)
        (repo / "HANDOFF.md").write_text("rules\n", encoding="utf-8")
        task = repo / "handoff" / "tasks" / "cad-wall.md"
        task.write_text("# cad wall\nOwner: claude:x\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(repo)], check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        clock = [dt.datetime(2026, 10, 29, 3, 23, tzinfo=BKK)]
        w = Watcher(_cfg(tmp), tmp / "out", repo, now=lambda: clock[0], home=str(home))

        # --- Codex: resume once, at reset + 60 s -----------------------------------
        sess = "01a1842a-0000-7000-8000-000000000001"  # not a real session: the real one may be running
        roll = home / ".codex" / "sessions" / "2026" / "10" / "29" / ("rollout-2026-10-29T03-18-50-%s.jsonl" % sess)
        roll.parent.mkdir(parents=True)
        _line(roll, {"timestamp": "2026-10-28T20:18:51Z", "type": "session_meta",
                     "payload": {"session_id": sess, "cwd": str(tmp)}})
        _line(roll, {"timestamp": "2026-10-28T20:22:51Z", "type": "response_item", "payload": {
            "type": "custom_tool_call_output", "error": {"message": "hit your usage limit. try again at 3:26 AM."}}})
        w.tick()
        t.ok(not [j for j in w.state["jobs"] if j["provider"] == "codex"],
             "quoted tool output cannot become a Codex limit", str(w.state["jobs"]))

        # forked rollout replaying an old parent turn + already-continued rollout -> ignored
        fork_sess = "01a1842a-0000-7000-8000-0000000000f1"
        fork_roll = roll.with_name("rollout-2026-10-29T03-22-51-%s.jsonl" % fork_sess)
        old_turn = "%012x-7000-8000-000000000001" % int(dt.datetime(2026, 10, 28, 19, 50, tzinfo=dt.timezone.utc).timestamp() * 1000)
        old_turn = "%s-%s-%s-%s-%s" % (old_turn[:8], old_turn[8:12], old_turn[13:17], old_turn[18:22], old_turn[23:])
        _line(fork_roll, {"timestamp": "2026-10-28T20:22:50Z", "type": "session_meta",
                          "payload": {"id": fork_sess, "session_id": sess, "forked_from_id": sess, "cwd": str(tmp)}})
        _line(fork_roll, {"timestamp": "2026-10-28T20:22:50.100Z", "type": "event_msg", "payload": {
            "type": "task_complete", "turn_id": old_turn,
            "error": {"message": "You’ve hit your usage limit. try again at 3:12 AM.",
                      "codex_error_info": "usage_limit_exceeded"}}})
        cont_sess = "01a1842a-0000-7000-8000-0000000000c1"
        cont_roll = roll.with_name("rollout-2026-10-29T03-22-52-%s.jsonl" % cont_sess)
        _line(cont_roll, {"timestamp": "2026-10-28T20:18:51Z", "type": "session_meta",
                          "payload": {"session_id": cont_sess, "cwd": str(tmp)}})
        _line(cont_roll, {"timestamp": "2026-10-28T20:20:00Z", "type": "event_msg", "payload": {
            "type": "task_complete", "error": {"message": "hit your usage limit. try again at 3:12 AM.",
                                               "codex_error_info": "usage_limit_exceeded"}}})
        _line(cont_roll, {"timestamp": "2026-10-28T20:22:00Z", "type": "event_msg", "payload": {"type": "task_started"}})
        w.tick()
        t.ok(not [j for j in w.state["jobs"] if j["provider"] == "codex"] and "codex" not in w.state["limited"],
             "replayed forked-turn and superseded Codex limits are ignored",
             str((w.state["jobs"], w.state["limited"])))
        _line(roll, {"timestamp": "2026-10-28T20:22:51.109Z", "type": "event_msg", "payload": {
            "type": "task_complete", "error": {"message": "You’ve hit your usage limit. Upgrade to Pro "
                                               "or try again at 3:26 AM.",
                                               "codex_error_info": "usage_limit_exceeded"}}})
        w.tick()
        jobs = [j for j in w.state["jobs"] if j["provider"] == "codex"]
        t.ok(len(jobs) == 1 and jobs[0]["kind"] == "resume", "a Codex limit schedules one resume", str(jobs))
        t.ok(jobs and jobs[0]["due"].startswith("2026-10-28T20:27:00"), "due at reset + 60 s (03:27 local)",
             jobs and jobs[0]["due"])
        w.tick()
        t.eq(len([j for j in w.state["jobs"] if j["provider"] == "codex"]), 1, "the same notice is not counted twice")
        clock[0] = dt.datetime(2026, 10, 29, 3, 26, 30, tzinfo=BKK)
        w.tick()
        t.eq(jobs[0]["status"] if jobs else None, "pending", "nothing is sent before reset + 60 s")
        clock[0] = dt.datetime(2026, 10, 29, 3, 27, 5, tzinfo=BKK)
        _settle(w, clock, t, lambda: w.state["jobs"][0]["status"] == "done", "the resume job runs and ends")
        sent = marks / ("codex-resume-%s.txt" % sess)
        t.ok(sent.exists() and "usage limit" in sent.read_text(encoding="utf-8"),
             "the continue prompt reached Codex for that session", str(list(marks.iterdir())))

        # --- a read-only question (advisor, review) has no work to hand over or resume ----
        ask = "01a1842a-0000-7000-8000-0000000000a1"
        ask_roll = roll.with_name("rollout-2026-10-29T03-23-00-%s.jsonl" % ask)
        _line(ask_roll, {"timestamp": "2026-10-28T20:23:00Z", "type": "session_meta",
                         "payload": {"session_id": ask, "cwd": str(repo), "originator": "codex_exec"}})
        _line(ask_roll, {"timestamp": "2026-10-28T20:23:01Z", "type": "turn_context",
                         "payload": {"sandbox_policy": {"type": "read-only"}, "note": "handoff/tasks/cad-wall.md"}})
        _line(ask_roll, {"timestamp": "2026-10-28T20:24:00Z", "type": "event_msg", "payload": {
            "type": "task_complete", "error": {"message": "hit your usage limit. try again at Nov 2nd, 2026 4:54 AM.",
                                               "codex_error_info": "usage_limit_exceeded"}}})
        before, goals_before, limited = len(w.state["jobs"]), len(w.state["goals"]), w.state["limited"].get("codex")
        w.tick()
        t.ok(len(w.state["jobs"]) == before and len(w.state["goals"]) == goals_before,
             "a limited read-only Codex question hands over and resumes nothing", str(w.state["jobs"][before:]))
        t.ok(w.state["limited"].get("codex") != limited, "but its limit is still recorded", str(w.state["limited"]))
        t.ok(any("READ_ONLY_LIMIT codex: question interrupted by quota" in event for event in w.state["events"]),
             "the interrupted question is reported in the watcher log", str(w.state["events"][-3:]))
        w.state["limited"]["codex"] = limited

        # --- resumed by hand already: skipped ----------------------------------------
        sess2 = "01a1842a-0000-7000-8000-000000000002"
        roll2 = roll.with_name("rollout-2026-10-29T03-30-00-%s.jsonl" % sess2)
        _line(roll2, {"timestamp": "2026-10-28T20:30:00Z", "type": "session_meta", "payload": {"session_id": sess2, "cwd": str(tmp)}})
        _line(roll2, {"timestamp": "2026-10-28T20:31:00Z", "type": "event_msg", "payload": {
            "type": "task_complete", "error": {"message": "hit your usage limit. try again at 3:40 AM.",
                                               "codex_error_info": "usage_limit_exceeded"}}})
        w.tick()
        _line(roll2, {"timestamp": "2026-10-28T20:41:00Z", "type": "event_msg", "payload": {"type": "task_started", "pad": "x" * 200}})
        clock[0] = dt.datetime(2026, 10, 29, 3, 41, 30, tzinfo=BKK)
        w.tick()
        j2 = [j for j in w.state["jobs"] if j["session"] == sess2]
        t.ok(j2 and j2[0]["status"] == "skipped", "a session already resumed by hand is not resumed again",
             j2 and j2[0]["status"])

        # --- Claude: short limit = nothing; quoted text = nothing --------------------
        proj = home / ".claude" / "projects" / "E--x"
        proj.mkdir(parents=True)
        tr = proj / "s1.jsonl"
        _line(tr, {"type": "user", "timestamp": "2026-10-28T20:40:00Z", "cwd": str(repo), "sessionId": "s1",
                   "message": {"role": "user", "content": [{"type": "tool_result",
                               "content": "You've hit your weekly limit · resets Nov 3, 9am <synthetic>"}]}})
        _line(tr, {"type": "assistant", "timestamp": "2026-10-28T20:40:30Z", "cwd": str(repo), "sessionId": "s1",
                   "message": {"model": "claude-opus-5-5", "content": [{"type": "text",
                               "text": "Codex wrote: You've hit your weekly limit · resets Nov 3, 9am (model <synthetic>)"}]}})
        _line(tr, {"type": "assistant", "timestamp": "2026-10-28T20:41:00Z", "cwd": str(repo), "sessionId": "s1",
                   "message": {"model": "claude-opus-5-5", "content": [{"type": "text",
                               "text": "Working on handoff/tasks/cad-wall.md step 3."}]}})
        _line(tr, {"type": "assistant", "timestamp": "2026-10-28T20:42:00Z", "cwd": str(repo), "sessionId": "s1",
                   "message": {"model": "<synthetic>", "content": [{"type": "text",
                               "text": "You've hit your session limit · resets 5am (Asia/Bangkok)"}]}})
        n = len(w.state["jobs"])
        w.tick()
        t.eq(len(w.state["jobs"]), n, "a short Claude limit or a quoted limit starts nothing")

        # --- Claude weekly: hand off to Codex, rounds until done ----------------------
        _line(tr, {"type": "assistant", "timestamp": "2026-10-28T20:43:00Z", "cwd": str(repo), "sessionId": "s1",
                   "message": {"model": "<synthetic>", "content": [{"type": "text",
                               "text": "You've hit your weekly limit · resets Nov 3, 9am (Asia/Bangkok)"}]}})
        _settle(w, clock, t, lambda: any(g.get("finished") for g in w.state["goals"].values()),
                "the handed-off work runs to an end")
        goals = list(w.state["goals"].values())
        g = goals[0] if goals else {}
        t.ok(g.get("worker") == "codex" and g.get("finished") == "done" and g.get("rounds") == 1,
             "weekly -> Codex, a second round, then done", str(g))
        hand = marks / "codex-start-new.txt"
        body = hand.read_text(encoding="utf-8") if hand.exists() else ""
        t.ok("HANDOFF.md" in body and "cad-wall.md" in body and "step 3" in body,
             "the handoff prompt names HANDOFF.md, the session's task file and its last words", body[:300])
        t.ok("Status: done" in task.read_text(encoding="utf-8"), "the worker really edited the task file")

        # --- Codex limited -> Gemini --------------------------------------------------
        w.state["limited"]["codex"] = (clock[0] + dt.timedelta(hours=3)).isoformat()
        task2 = repo / "handoff" / "tasks" / "next.md"
        task2.write_text("# next\n", encoding="utf-8")
        tr2 = proj / "s2.jsonl"
        _line(tr2, {"type": "assistant", "timestamp": "2026-10-28T20:44:00Z", "cwd": str(repo), "sessionId": "s2",
                    "message": {"model": "claude-opus-5-5", "content": [{"type": "text", "text": "on handoff/tasks/next.md"}]}})
        _line(tr2, {"type": "assistant", "timestamp": "2026-10-28T20:45:00Z", "cwd": str(repo), "sessionId": "s2",
                    "message": {"model": "<synthetic>", "content": [{"type": "text",
                                "text": "You've hit your weekly limit · resets Nov 3, 9am (Asia/Bangkok)"}]}})
        w.tick()
        g2 = [g for g in w.state["goals"].values() if any("next.md" in x for x in g["tasks"])]
        t.ok(g2 and g2[0].get("worker") == "gemini_argon",
             "Codex limited: the handoff goes to Gemini 4 Argon (the full fallback; regular Gemini only after it, small steps)", str(g2))

        # --- old notice ignored ---------------------------------------------------------
        tr3 = proj / "s3.jsonl"
        _line(tr3, {"type": "assistant", "timestamp": "2026-10-26T20:45:00Z", "cwd": str(repo), "sessionId": "s3",
                    "message": {"model": "<synthetic>", "content": [{"type": "text",
                                "text": "You've hit your weekly limit · resets Nov 3, 9am (Asia/Bangkok)"}]}})
        n = len(w.state["goals"])
        w.tick()
        t.eq(len(w.state["goals"]), n, "a limit older than the history window is ignored")

        # --- 5-hour Claude limit wording & pinger _resolve_exe ------------------
        from limitwatch.agents import AgentRegistry
        from limitwatch.pinger import _resolve_exe
        sample_5h = "You've hit your 5-hour limit · resets 5:40am (Asia/Bangkok) · out of usage credits"
        t.ok(w.matcher.is_limit("claude", sample_5h),
             "Claude 5-hour limit wording matches ai_watch.json", sample_5h)
        reg = AgentRegistry.load(F.CODE / "config" / "ai_agents.json")
        t.ok(reg.is_limit("claude", sample_5h),
             "Claude 5-hour limit wording matches ai_agents.json", sample_5h)
        t.ok(w.matcher.is_limit("codex", sample_5h) and reg.is_limit("codex", sample_5h),
             "Codex 5-hour limit wording matches ai_watch.json and ai_agents.json", sample_5h)
        gem_5h = "You have exhausted your 5-hour quota"
        t.ok(w.matcher.is_limit("gemini", gem_5h) and w.matcher.is_limit("gemini_argon", gem_5h) and reg.is_limit("gemini", gem_5h),
             "Gemini 5-hour quota wording matches ai_watch.json and ai_agents.json", gem_5h)
        ps1 = (F.CODE / "tools" / "rc_watchdog.ps1").read_text(encoding="utf-8", errors="replace")
        t.ok("ai_watch.py" in ps1 and r"_out\ai_watch\stop" in ps1,
             "Prasan rc_watchdog.ps1 ensures ai_watch.py start while respecting _out\\ai_watch\\stop")
        fake_bin = tmp / ".local" / "bin"
        fake_bin.mkdir(parents=True, exist_ok=True)
        fake_cli = fake_bin / ("dummy_cli_probe.exe" if os.name == "nt" else "dummy_cli_probe")
        fake_cli.write_text("", encoding="utf-8")
        if os.name == "nt":
            t.eq(_resolve_exe("dummy_cli_probe", home=tmp), str(fake_cli),
                 "pinger resolves ~/.local/bin/<cmd>.exe on Windows")
        t.eq(_resolve_exe("nonexistent_cli_xyz_999", home=tmp), None,
             "pinger returns None for missing CLI so mocked popen_fn keeps original argv")
        t.ok(r".local\ai_watch\stop" in ps1 and "watcher.pid" in ps1,
             "rc_watchdog.ps1 checks .local\\ai_watch\\stop and skips start when watcher.pid is alive")
        td = tmp / "code_watch"
        (td / "limitwatch").mkdir(parents=True)
        (td / "ai_watch.py").write_text("v = 1\n", encoding="utf-8")
        (td / "limitwatch" / "lease_dispatch.py").write_text("v = 1\n", encoding="utf-8")
        base_m = ai_watch.code_mtimes(td)
        t.ok(not ai_watch.code_changed(base_m, td), "unchanged watcher code does not trigger reload")
        (td / "limitwatch" / "lease_dispatch.py").write_text("v = 2\n", encoding="utf-8")
        os.utime(td / "limitwatch" / "lease_dispatch.py", (time.time() + 2, time.time() + 2))
        t.ok(ai_watch.code_changed(base_m, td), "updated limitwatch module triggers watcher reload")

        again = td / "a folder" / "again.py"         # os.execv lost arguments with a space: AI Watch died at every update
        again.parent.mkdir()
        again.write_text("import json, pathlib, sys\npathlib.Path(sys.argv[1]).write_text(json.dumps(sys.argv[1:]))\n",
                         encoding="utf-8")
        args = [str(td / "a folder" / "out file.json"), "two words", "run"]
        ai_watch.relaunch([str(again)] + args).wait(60)
        got = Path(args[0]).read_text(encoding="utf-8") if Path(args[0]).exists() else "[]"
        t.eq(json.loads(got), args, "the restart after a code change keeps every argument")

        for _ in range(100):  # let the fake workers end before the folder goes
            w.tick()
            if not any(j["status"] == "running" for j in w.state["jobs"]):
                break
            time.sleep(0.1)
