"""ai_watch owns a dispatched task until it is done (user 2026-12-11).

Incident 2026-12-11: Claude's CLI was not on PATH so every Claude dispatch failed after the
lease was claimed; a briefed AI answered once and exited; nothing was resent; no AI was
stopped before its limit. Real git repo with a bare origin and real processes (a small fake
AI script) in a temporary folder. The clock and the quota readings are fakes; no AI is called.
"""
import datetime as dt
import json
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "tools"
TITLE = "A dispatched task is followed until done: resend, stall, near limit, wait, resume"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
BKK = dt.timezone(dt.timedelta(hours=7))
NOW = dt.datetime(2026, 12, 11, 4, 0, tzinfo=BKK)

# mode file: ack = answer and exit, hang = sleep, work = finish the task and push
FAKE = '''import subprocess, sys, time
from pathlib import Path
mode = Path(sys.argv[1]).read_text().strip()
if mode == "mute":
    time.sleep(120)
print("received", flush=True)
if mode == "hang":
    Path("half.py").write_text("x = 1\\n")
    time.sleep(120)
if mode == "work":
    f = Path("handoff/tasks/demo.md")
    f.write_text(f.read_text().replace("Status: doing", "Status: done"))
    for a in (["add", "-A", "handoff"], ["commit", "-qm", "work"], ["push", "-q", "origin", "HEAD"]):
        subprocess.run(["git"] + a, check=True)
'''

TASK = ("# demo\n\nOwner: \nConversation: \nLease-until: \nStatus: doing\nQueue: auto\n"
        "Updated: 2026-12-11 03:00 +0700\nBranch: claude/demo\nLast commit: -\n\n## Next\n1. go\n")


def _git(cwd, *args):
    return subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout


class World:
    def __init__(self, tmp, name):
        from limitwatch.agents import AgentRegistry
        from limitwatch.lease_dispatch import LeaseDispatcher
        from limitwatch.pinger import AgentPinger
        from limitwatch.reset_time import ResetClock

        base = Path(tmp) / name
        origin, self.repo = base / "origin.git", base / "repo"
        origin.mkdir(parents=True)
        _git(origin, "init", "-q", "--bare", "-b", "main")
        _git(base, "clone", "-q", str(origin), "repo")
        for k, v in (("user.name", "qc"), ("user.email", "qc"), ("core.autocrlf", "false")):
            _git(self.repo, "config", k, v)
        (self.repo / ".gitignore").write_text(".local/\n")
        (self.repo / "handoff" / "tasks").mkdir(parents=True)
        _git(self.repo, "checkout", "-q", "-b", "main")
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-qm", "start")
        _git(self.repo, "push", "-q", "origin", "main")
        _git(self.repo, "checkout", "-q", "-b", "claude/demo")
        self.task = self.repo / "handoff" / "tasks" / "demo.md"
        self.task.write_text(TASK, newline="\n")
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-qm", "task")
        _git(self.repo, "push", "-q", "-u", "origin", "claude/demo")
        self.mode = base / "mode"
        fake = base / "fake_ai.py"
        fake.write_text(FAKE)
        cfg = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
        for spec in cfg["agents"].values():
            spec.pop("stall_minutes", None)
            for sec in ("dispatch", "fresh_dispatch", "tier_dispatch", "review"):
                spec[sec] = {"argv": ["{python}", str(fake), str(self.mode), "{prompt}"]}
        self.state, self.events = {}, []
        self.reg = AgentRegistry(cfg)
        self.pinger = AgentPinger(self.reg, ResetClock({}), self.repo, self.state)
        self.d = LeaseDispatcher(self.reg, self.pinger, self.repo, self.state, event_fn=self.events.append)
        self.d.completion.review.gh = lambda args, cwd: 0
        self.jobs = self.state["auto_jobs"]

    def start(self, mode, agent="claude"):
        import handoff_lease as L
        self.mode.write_text(mode)
        task = L.Task("demo", self.task.read_text())
        return self.d._dispatch_task(self.task, task, agent, "hard", NOW, self.jobs, {}, cwd=self.repo,
                                     branch="claude/demo")

    def wait(self):
        for p in list(self.d._procs.values()):
            p.wait(timeout=60)

    def stop_all(self):
        for p in list(self.d._procs.values()):
            if p.poll() is None:
                p.kill()
                p.wait(timeout=10)


def run(t):
    # Real processes and Git, but a disposable queue must not consume the live machine's heavy slot.
    with patch("limitwatch.lease_dispatch.heavy_busy", return_value=False):
        _run(t)


def _gemini_replay(t, tmp):
    import handoff_lease as L
    from limitwatch.agents import AgentRegistry
    from types import SimpleNamespace

    for incident, previous in (("face-google-enroll", "gemini"), ("face-duplicate-report-multi-embed", "codex")):
        w = World(tmp, incident)
        # Use the real command template, intercept the process before it can call an AI.
        real = AgentRegistry.load(F.CODE / "config" / "ai_agents.json")
        w.reg.agents["gemini"]["tier_dispatch"] = real.get("gemini")["tier_dispatch"]
        launches = []
        w.d.popen_fn = lambda argv, **kw: launches.append(argv) or SimpleNamespace(pid=None)
        w.d._is_ready = lambda agent, *args: agent == "gemini"
        job = w.jobs["demo"] = dict(task="demo", agent=previous, cwd=str(w.repo), branch="claude/demo",
                                    tier="hard", requested_model=w.reg.tier_model(previous, "hard"))
        if previous == "gemini":
            got = w.d.completion._again("demo", job, NOW, {}, worked=False)
            t.eq(got, [("escalate", "demo", "gemini", "architect")], incident + " hard stall escalates")
        else:
            job.update(tier="architect", waiting=True, next="codex")
            got = w.d.check_auto_jobs(NOW + dt.timedelta(hours=4))
            t.eq(got, [("wake", "demo", "gemini", "architect")], incident + " Codex limit then Gemini wake")
        held = L.Task("demo", w.task.read_text(encoding="utf-8"))
        t.eq((held.owner, held.f.get("Tier")), ("gemini", "architect"), incident + " keeps the assessed tier")
        if previous == "gemini":
            w.jobs["demo"]["requested_model"] = "gemini-4-carbon-high"
            w.d._start_tracked("gemini", held, "fresh_resume", w.repo, NOW + dt.timedelta(minutes=1))
            t.eq(len(launches), 2, "fresh takeover replaces historical Carbon request")
        tracked = w.jobs["demo"]
        t.eq((tracked["tier"], tracked["requested_model"], tracked["requested_effort"]),
             ("architect", "gemini-4-neon-high", "high"), incident + " tracks Neon high")
        for argv in launches:
            t.eq(argv[argv.index("--tier") + 1], "architect", incident + " wrapper receives original tier")
            t.ok("--model" not in argv, incident + " no stale model override")


def _phase_effort_replay(t, tmp):
    """User 2027-01-01: a managed first implementation try of hard/architect work asks for medium; explicit planning,
    evidence-triggered escalation, and failed tries ask for high, preserved across hand-over and wake. Gemini stays
    unchanged and claude_agy is not raised. Uses real command templates with intercepted Popen."""
    import escalate
    import handoff_lease as L
    from limitwatch import token_budget as TB
    from limitwatch.agents import AgentRegistry
    from limitwatch.jobs import record_run_usage
    from types import SimpleNamespace

    real = AgentRegistry.load(F.CODE / "config" / "ai_agents.json")
    for agent in ("codex", "claude"):
        w = World(tmp, "phase-" + agent)
        w.reg.agents[agent]["tier_dispatch"] = real.get(agent)["tier_dispatch"]
        launches = []
        w.d.popen_fn = lambda argv, **kw: launches.append(argv) or SimpleNamespace(pid=None)
        want_model = w.reg.resolve_tier(agent, "hard")[0]

        def seen(label, want):
            argv, job = launches[-1], w.jobs["demo"]
            t.eq((argv[argv.index("--effort") + 1], job["requested_effort"], job["requested_model"]),
                 (want, want, want_model), "%s %s" % (agent, label))

        # 1. First hard try asks for medium and keeps the hard model.
        w.d._dispatch_task(w.task, L.Task("demo", w.task.read_text(encoding="utf-8")), agent, "hard", NOW, w.jobs, {},
                           cwd=w.repo, branch="claude/demo")
        seen("first hard try asks for medium", "medium")
        # 2. Quota wake/resume, progress resend (worked=True), and transient retry without failure keep medium.
        w.d._start_tracked(agent, L.Task("demo", w.task.read_text(encoding="utf-8")), "fresh_resume", w.repo,
                           NOW + dt.timedelta(minutes=1))
        seen("wake without failure keeps medium", "medium")
        w.d.completion._again("demo", w.jobs["demo"], NOW + dt.timedelta(minutes=1, seconds=20), None, worked=True)
        seen("progress resend (worked=True) keeps medium", "medium")
        w.d.completion._again("demo", w.jobs["demo"], NOW + dt.timedelta(minutes=1, seconds=40), None, worked=False,
                              res={"kind": "transient", "action": "retry"})
        seen("transient outage retry keeps medium", "medium")
        t.ok(not w.state.get("token_budget", {}).get("demo", {}).get("high_effort"),
             "%s progress resend and transient retry leave high_effort unset" % agent)
        # 3. Retry without progress escalates hard -> architect at high and preserves high across hand-over, wake, fold, and BUSY requeue.
        w.d.completion._again("demo", w.jobs["demo"], NOW + dt.timedelta(minutes=2), None, worked=False)
        seen("no-progress escalation upgrades to high", "high")
        t.ok(w.state.get("token_budget", {}).get("demo", {}).get("high_effort") is True,
             "%s no-progress escalation persists high_effort in state" % agent)
        w.d.completion._start_next("demo", w.jobs["demo"], agent, NOW + dt.timedelta(minutes=3), None, "HANDOFF")
        seen("quota hand-over after escalation preserves high", "high")
        # Even after BUSY_CODE/fold pops auto_jobs, _start_tracked and re-dispatch preserve high_effort.
        w.d.completion.new_budget("demo", NOW + dt.timedelta(minutes=3))
        w.jobs.pop("demo", None)
        w.d._start_tracked(agent, L.Task("demo", w.task.read_text(encoding="utf-8")), "fresh_resume", w.repo,
                           NOW + dt.timedelta(minutes=4))
        seen("wake/requeue after fold or BUSY_CODE preserves high", "high")
        # 4. Failed try (## Tried) and Stronger line keep high on fresh wake even without state.
        w.d.completion.budget_done("demo", NOW + dt.timedelta(minutes=4))
        text = escalate.fail(w.task.read_text(encoding="utf-8"), agent, "first way", "still broken", NOW, tier="hard")
        for label, body in (("retry after a failed try asks for high", text),
                            ("a Stronger line keeps high on the next wake",
                             escalate.stronger(text, "gemini", "gemini looked at it and found the cause", NOW))):
            w.task.write_text(body, newline="\n")
            w.d._start_tracked(agent, L.Task("demo", body), "fresh_resume", w.repo, NOW + dt.timedelta(minutes=5))
            seen(label, "high")
        # 5. Explicit Role: planner starts at high on first try (both dispatch and send dry-run helper).
        w.d.completion.budget_done("demo", NOW + dt.timedelta(minutes=5))
        plan_body = "# demo\n\nOwner:\nStatus: doing\nQueue: auto\nRole: planner\nTier: architect\nBranch: claude/demo\n\n## Next\n1. plan\n"
        w.task.write_text(plan_body, newline="\n")
        plan_task = L.Task("demo", plan_body)
        t.eq(w.d.launch_effort_for(agent, "architect", plan_task), "high",
             "%s send dry-run helper gives Role: planner high effort" % agent)
        w.d._dispatch_task(w.task, plan_task, agent, "architect", NOW + dt.timedelta(minutes=6), w.jobs, {},
                           cwd=w.repo, branch="claude/demo")
        seen("Role: planner starts at high on first try", "high")

    # 6. Gemini stays unchanged and claude_agy stays medium even after a failed try.
    for agent, want_effort in (("gemini", "high"), ("claude_agy", "medium")):
        w = World(tmp, "phase-" + agent)
        w.reg.agents[agent]["tier_dispatch"] = real.get(agent)["tier_dispatch"]
        launches = []
        w.d.popen_fn = lambda argv, **kw: launches.append(argv) or SimpleNamespace(pid=None)
        body = escalate.fail(w.task.read_text(encoding="utf-8"), agent, "first way", "still broken", NOW, tier="hard")
        w.task.write_text(body, newline="\n")
        w.d._dispatch_task(w.task, L.Task("demo", body), agent, "hard", NOW, w.jobs, {}, cwd=w.repo, branch="claude/demo")
        t.eq(w.jobs["demo"]["requested_effort"], want_effort, "%s keeps configured effort %s" % (agent, want_effort))
        t.ok("--effort" not in launches[-1], "%s tier_dispatch argv unchanged (no --effort flag)" % agent, str(launches[-1]))

    # 7. Forecast compatibility: mixed medium/high requested_effort rows still compute round_tokens cleanly.
    usage_log = Path(tmp) / "phase-forecast" / "token_usage.jsonl"
    for idx, eff in enumerate(("medium", "high", "medium")):
        record_run_usage(usage_log, {"task": "p%d" % idx, "agent": "codex", "tier": "hard", "rc": 0,
                                     "requested_model": "gpt-6.2-sol", "requested_effort": eff},
                         {"status": "reported", "source": "codex_rollout",
                          "input_tokens": 200_000, "cached_input_tokens": 100_000, "output_tokens": 5_000}, now=NOW)
    rows = TB.read_rows(usage_log)
    t.eq([r["requested_effort"] for r in rows], ["medium", "high", "medium"],
         "token_usage.jsonl records exact medium/high requested_effort")
    t.eq(TB.round_tokens(rows, "codex", "hard"), 205_000,
         "round_tokens stays compatible across medium and high phase-effort rounds")


def _run(t):
    from limitwatch.quota import AgentQuota, QuotaBucket

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        _gemini_replay(t, tmp)
        _phase_effort_replay(t, tmp)
        # An operator can reserve one provider without stopping a difficult task.
        w = World(tmp, "provider-off")
        w.reg.control_dir = Path(tmp) / "provider-off-switches"
        original = w.start("hang", agent="codex")
        try:
            w.reg.set_enabled("codex", False)
            w.reg.set_enabled("claude", False)
            w.reg.set_enabled("gemini", False)
            w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
            t.ok(original.poll() is not None and w.jobs["demo"].get("waiting"),
                 "OFF stops managed worker and retains a waiting hard task")
            remote_task = _git(w.repo, "show", "origin/claude/demo:handoff/tasks/demo.md")
            import handoff_lease as L
            t.ok(not L.Task("demo", remote_task).owner and L.Task("demo", remote_task).f.get("Queue") == "auto",
                 "stopped worker's lease is released and queued on origin")
            w.reg.set_enabled("gemini", True)
            w.mode.write_text("work")
            actions = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=2))
            t.ok(actions and w.jobs["demo"]["agent"] == "gemini" and w.jobs["demo"]["tier"] == "hard",
                 "enabled provider takes the hard task at its original tier", repr(actions))
            w.wait()
        finally:
            w.stop_all()

        # 1. an AI that only answers and exits is not "done": sent again, then another AI, then give up
        w = World(tmp, "ack")
        w.start("ack")
        w.wait()
        log = Path(w.jobs["demo"]["log"])
        t.ok("received" in log.read_text(), "the AI's own output is kept in its job log", log.read_text()[:100])
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(got and got[0][0] == "escalate" and got[0][3] == "architect" and "demo" in w.jobs,
             "answered and exited without work: escalated to architect", repr(got))
        for i in range(2, 6):
            w.wait()
            got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=i))
            if got and got[0][0] == "gave_up":
                break
        body = w.task.read_text()
        t.ok(got and got[0][0] == "gave_up" and "demo" not in w.jobs and "Queue: auto" not in body and "task is unfinished" in body,
             "all evaluated methods exhausted: unfinished evidence retained", repr((got, body[:300])))

        import handoff_fields as HF
        t.ok(not HF.problems(body) if hasattr(HF, "problems") else True, "the stopped task file is still a valid one", body[:200])

        # 2. real work marked done and pushed ends the job
        w = World(tmp, "work")
        w.start("work")
        w.wait()
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(got == [] and "demo" not in w.jobs and any("AUTO_DONE" in e for e in w.events),
             "Status: done on origin: the job is finished, nothing more is sent", repr((got, w.events[-3:])))

        # 3. running but silent: stopped after stall_minutes and started again
        w = World(tmp, "stall")
        first = w.start("hang")
        import time
        for _ in range(100):
            if (w.repo / "half.py").exists():
                break
            time.sleep(0.1)
        w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))          # sees the new file: progress
        w.mode.write_text("ack")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=5))
        t.ok(got == [] and first.poll() is None, "quiet for 4 minutes: left alone", repr(got))
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=12))
        t.ok(first.poll() is not None and got and "demo" in w.jobs,
             "no progress for stall_minutes: stopped and sent again", repr((got, w.events[-4:])))
        w.stop_all()

        # taken and never moved: no file, commit or output (a Gemini send sat 45 minutes, 2026-12-11)
        w = World(tmp, "mute")
        first = w.start("mute")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=4))
        t.ok(got == [] and first.poll() is None, "silent for 4 minutes after the send: left alone", repr(got))
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=9))
        t.ok(first.poll() is not None and any(e.startswith("STALL") for e in w.events),
             "never moved: stopped after start_stall_minutes, sooner than stall_minutes", repr((got, w.events[-4:])))
        w.stop_all()

        from limitwatch.agents import AgentRegistry
        real = AgentRegistry(json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8")))
        argvs = [real.format_argv("gemini", s, cwd="x", log="y", prompt="p", tier="hard") for s in ("dispatch", "tier_dispatch")]
        t.ok(all(Path(a[1]).is_absolute() and Path(a[1]).is_file() for a in argvs),
             "the wrapper is the watcher's own file, never the task branch's old copy", repr([a[:2] for a in argvs]))

        # 4. near the limit: stop, keep the work, hand to the next AI
        w = World(tmp, "limit")
        (w.repo / "kept.py").write_text("a = 1\n")
        (w.repo / "unowned.py").write_text("original\n")
        w.task.write_text(w.task.read_text() + "\n## File status\n| File | Change | State | Verification | Commit |\n| kept.py | owned edit | modified | not run | uncommitted |\n", encoding="utf-8")
        _git(w.repo, "add", "kept.py", "unowned.py", "handoff/tasks/demo.md")
        _git(w.repo, "commit", "-qm", "kept")
        first = w.start("hang", agent="gemini")
        (w.repo / "kept.py").write_text("a = 2\n")
        (w.repo / "unowned.py").write_text("someone else\n")
        _git(w.repo, "add", "unowned.py")
        ready = w.repo / "half.py"
        for _ in range(100):
            if ready.exists() or first.poll() is not None:
                break
            time.sleep(0.1)
        reset = NOW + dt.timedelta(hours=2)
        def reading(left, minute, until=reset):
            return {"gemini": AgentQuota("gemini", status="ok", buckets=[QuotaBucket("5h", left, until)],
                                         observed_at=NOW + dt.timedelta(minutes=minute))}

        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1), quotas=reading(40, 1))
        t.ok(ready.exists() and got == [] and first.poll() is None, "one reading, speed unknown: left alone",
             repr((ready.exists(), first.poll(), got)))
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=2), quotas=reading(10, 2))
        subjects = _git(w.repo, "log", "--format=%s", "-5")
        t.ok(first.poll() is not None and got and got[0][0] == "handoff" and got[0][2] != "gemini",
             "30% a minute with 10% left: stopped before the limit, handed to another AI", repr((got, w.events[-4:])))
        t.ok("WIP: gemini" in subjects and _git(w.repo, "show", "HEAD~1:kept.py") == "a = 2\n",
             "its unfinished edit is committed before the hand-over", subjects)
        t.eq(_git(w.repo, "show", "HEAD:unowned.py"), "original\n",
             "WIP and claim commits preserve unrelated staged edits")
        t.eq((w.repo / "unowned.py").read_text(), "someone else\n",
             "unowned content remains on disk")
        w.stop_all()

        from limitwatch.burn import BurnRate

        def waits(pairs, until=reset):
            rate = BurnRate({})
            for minute, left in pairs:
                q = AgentQuota("x", status="ok", buckets=[QuotaBucket("5h", left, until)],
                               observed_at=NOW + dt.timedelta(minutes=minute))
                rate.note({"x": q}, NOW + dt.timedelta(minutes=minute))
            return rate.runs_out("x", q, NOW + dt.timedelta(minutes=pairs[-1][0]), 8, 1)

        t.ok(not waits([(0, 9), (15, 8)]), "8% left but used slowly: hours remain, no hand-over", "")
        t.ok(waits([(0, 60), (2, 20)]), "20% left but used fast: hand over now", "")
        t.ok(not waits([(0, 20), (2, 6)], until=NOW + dt.timedelta(minutes=2, seconds=30)),
             "the window resets before it runs out: no hand-over", "")
        t.ok(waits([(0, 1)]), "almost nothing left: hand over even with no speed yet", "")
        quota = AgentQuota("claude", "ok", [QuotaBucket("5h", 0, reset), QuotaBucket("week", 100)])
        deadline, windows = w.d.completion.near_limit("claude", {"claude": quota}, NOW) or (None, ())
        t.eq((deadline, [b.window for b in windows]), (reset, ["5h"]),
             "the forecast excludes an unused window with no reset time")

        # Claude's own /usage answer is read, with no model call
        from limitwatch.quota import QuotaReader
        text = ("Current session: 44% used \u00b7 resets Dec 11, 3:40pm (Asia/Bangkok)\n"
                "Current week (all models): 73% used \u00b7 resets Dec 15, 8pm (Asia/Bangkok)\n")
        asked = []
        reader = QuotaReader(w.reg, run_fn=lambda argv, timeout: (asked.append(argv), (0, text, ""))[1])
        q = reader.read("claude", NOW)
        got = [(b.window, round(b.left_percent), b.reset_at and b.reset_at.astimezone(BKK).strftime("%m-%d %H:%M"))
               for b in q.buckets]
        t.ok(got == [("5h", 56, "12-11 15:40"), ("week", 27, "12-15 20:00")] and "/usage" in asked[0],
             "Claude quota comes from `claude -p /usage`", repr((got, asked)))

        # 5. every AI limited: the job waits, then starts by itself after the reset
        w = World(tmp, "wait")
        w.start("ack")
        w.wait()
        far = (dt.datetime.now(BKK) + dt.timedelta(days=3650)).isoformat()
        w.state["limited"] = {a: far for a in w.reg.ids()}
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(got == [] and w.jobs.get("demo", {}).get("waiting"), "no AI free: the job is kept waiting",
             repr((got, w.jobs.get("demo"))))
        w.state["limited"], w.state["availability"] = {}, {}
        w.mode.write_text("work")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(hours=2))
        t.ok(got and got[0][0] == "wake", "limit reset: it starts again by itself", repr(got))
        w.wait()
        w.d.check_auto_jobs(NOW + dt.timedelta(hours=3))
        t.ok("demo" not in w.jobs, "and is followed to done", repr(w.events[-3:]))

        # 6. a program that is not installed must not keep the lease
        w = World(tmp, "missing")
        for sec in ("dispatch", "tier_dispatch"):
            w.reg.agents["claude"][sec] = {"argv": ["no-such-ai-cli", "{prompt}"]}
        proc = w.start("ack")
        body = w.task.read_text()
        import handoff_lease as L
        t.ok(proc is None and "demo" not in w.jobs and not L.Task("demo", body).owner
             and any("LAUNCH_FAILED" in e for e in w.events),
             "launch fails: the lease is released and the event says why", repr((body[:200], w.events[-2:])))

        # claude.exe sits in ~/.local/bin, off PATH: every start goes through the resolver
        import limitwatch.lease_dispatch as LD
        real = LD._resolve_exe
        LD._resolve_exe = lambda cmd: sys.executable if cmd == "off-path-ai" else real(cmd)
        try:
            w = World(tmp, "offpath")
            for sec in ("dispatch", "tier_dispatch"):
                w.reg.agents["claude"][sec] = {"argv": ["off-path-ai", "-c", "print('found')", "{prompt}"]}
            proc = w.start("ack")
            w.wait()
            t.ok(proc is not None and "found" in Path(w.jobs["demo"]["log"]).read_text(),
                 "a CLI outside PATH is found and started", repr(w.events[-2:]))
        finally:
            LD._resolve_exe = real

        # 7. handoff.py send runs in another process: the watcher adopts its job
        w = World(tmp, "inbox")
        w.d.completion.hand_in({"task": "demo", "agent": "codex", "tier": "hard", "at": NOW.isoformat(),
                                "pid": None, "log": str(w.repo / "x.log"), "cwd": str(w.repo),
                                "branch": "claude/demo"})
        w.mode.write_text("work")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        w.wait()
        w.d.check_auto_jobs(NOW + dt.timedelta(minutes=2))
        t.ok(got and "demo" not in w.jobs, "a sent task is followed and resent like any other", repr(w.events[-4:]))

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # 8. send while another AI holds it: wait; take over only when that AI is proven stopped at its limit
        import handoff_lease as L
        w = World(tmp, "held")
        held = L.claim(w.task.read_text(), "gemini:app", NOW, "app", 600)
        w.task.write_text(held + "\n## File status\n| File | Change | State | Verification | Commit |\n| kept.py | owned edit | modified | not run | uncommitted |\n", newline="\n")
        (w.repo / "kept.py").write_text("a = 1\n")
        _git(w.repo, "add", "-A")
        _git(w.repo, "commit", "-qm", "owner work")
        (w.repo / "kept.py").write_text("a = 2\n")
        w.d.completion.request({"task": "demo", "agent": "codex", "tier": "hard", "at": NOW.isoformat(),
                                "cwd": str(w.repo), "branch": "claude/demo", "log": ""})
        w.mode.write_text("work")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=30))
        t.ok(got == [] and not w.d._procs, "owner holds a live lease and is not at a limit: wait", repr(got))
        w.state["limited"] = {"gemini": (NOW + dt.timedelta(hours=3)).isoformat()}
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=31))
        t.ok(got == [] and not w.d._procs,
             "quota exhaustion alone does not prove the owner stopped", repr(got))
        # Stop evidence permits takeover, but supplies no dirty snapshot.
        w.d.owner_stopped = lambda *args: True
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=32))
        try:
            t.ok(got and got[0][:3] == ("takeover", "demo", "codex")
                 and _git(w.repo, "show", "origin/claude/demo:kept.py").strip() == "a = 1"
                 and (w.repo / "kept.py").read_text().strip() == "a = 2",
                 "an untracked stop permits takeover and retains unproven edits locally", repr(got))
            w.wait()
        finally:
            w.stop_all()

        w = World(tmp, "tracked-send")
        w.task.write_text(w.task.read_text() + "\n## File status\n| File | Change | State | Verification | Commit |\n"
                          "| old.py | owned file | modified | not run | uncommitted |\n"
                          "| half.py | owned file | modified | not run | uncommitted |\n", encoding="utf-8")
        (w.repo / "old.py").write_text("old = 1\n")
        _git(w.repo, "add", "-A")
        _git(w.repo, "commit", "-qm", "before takeover")
        _git(w.repo, "push", "-q")
        (w.repo / "old.py").write_text("old = 2\n")
        _git(w.repo, "add", "old.py")
        first = w.start("mute", "gemini")
        try:
            original = w.jobs.pop("demo")
            w.d.completion.hand_in(original)
            (w.repo / "half.py").write_text("half = 1\n")
            w.d.completion.request({"task": "demo", "agent": "codex", "tier": "simple", "at": NOW.isoformat(),
                                    "cwd": str(w.repo), "branch": "claude/demo", "log": ""})
            tracked = w.d.completion.incoming_jobs().get("demo", {})
            got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
            job = w.jobs["demo"]
            t.ok(got == [] and first.poll() is None and tracked.get("pid") == job.get("pid") == first.pid
                 and original.get("conversation") == job.get("conversation")
                 and "old.py" in job.get("pre_dirty", []),
                 "a pending send preserves the live process and its checkpoint provenance", repr(got))
            first.kill()
            first.wait(timeout=10)
            got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=2))
            t.ok(got and got[0] == ("takeover", "demo", "codex", "hard")
                 and _git(w.repo, "show", "origin/claude/demo:half.py").strip() == "half = 1"
                 and _git(w.repo, "show", "origin/claude/demo:old.py").strip() == "old = 1"
                 and _git(w.repo, "diff", "--cached", "--name-only").strip() == "old.py",
                 "tracked takeover pushes the stopped attempt's work and preserves the preexisting staged file", repr(got))
        finally:
            w.stop_all()

        w = World(tmp, "released")
        w.d.completion.request({"task": "demo", "agent": "codex", "tier": "hard", "at": NOW.isoformat(),
                                "cwd": str(w.repo), "branch": "claude/demo", "log": ""})
        w.mode.write_text("work")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(got and got[0][2] == "codex", "lease released: the waiting order is sent", repr(got))
        w.wait()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # an empty round with nobody else to take it: wait a little, longer each time
        w = World(tmp, "backoff")
        w.start("ack")
        w.wait()
        far = (dt.datetime.now(BKK) + dt.timedelta(days=3650)).isoformat()
        w.state["limited"] = {a: far for a in w.reg.ids() if a != "claude"}
        w.d.check_auto_jobs(NOW + dt.timedelta(seconds=30))        # first retry: at once
        w.wait()
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        job = w.jobs.get("demo", {})
        t.ok(got == [] and job.get("not_before") and any("BACKOFF" in e for e in w.events),
             "failed with no other AI: no instant restart loop", repr((got, job, w.events[-3:])))
        import handoff_lease as L
        t.ok(not L.Task("demo", w.task.read_text(encoding="utf-8")).owner,
             "backoff releases the lease while waiting", w.task.read_text(encoding="utf-8")[:200])
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1, seconds=5))
        t.ok(got == [], "still waiting after 5 s", repr(got))
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=2))
        t.ok(got and got[0][0] == "wake", "then it starts again by itself", repr(got))
        w.stop_all()

        # a job that dies is noticed within seconds, not at the next 60 s pass
        import time
        import ai_watch
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

        class Sleeper:
            cfg = {"poll_seconds": 60, "job_poll_seconds": 60, "control": {"stop_check_seconds": 0.2}}
            state = {"jobs": [], "auto_jobs": {"demo": {"pid": proc.pid}}}
            now = staticmethod(lambda: NOW)

        threading.Timer(1.0, lambda: (proc.kill(), proc.wait())).start()      # unreaped = still alive on Linux
        began = time.time()
        ai_watch.nap(Sleeper(), Path(tmp) / "no-stop-flag")
        took = time.time() - began
        proc.wait(timeout=10)
        t.ok(took < 10, "a killed job ends the watcher's sleep", "%.1f s" % took)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # talking without changing anything is a loop; the same error twice goes to someone else
        w = World(tmp, "loop")
        first = w.start("hang")
        job = w.jobs["demo"]
        c = w.d.completion
        for _ in range(100):
            if (w.repo / "half.py").exists():
                break
            time.sleep(0.1)
        c.looping(job, NOW + dt.timedelta(minutes=21))                  # the new file counts as work
        got = []
        for minute in (42, 63):
            with open(job["log"], "a") as f:
                f.write("still thinking\n" * 20)
            got = got or c.looping(job, NOW + dt.timedelta(minutes=minute))
        t.ok(got and "2 checkpoints" in got, "two checkpoints of talk with no change: a loop", repr(got))
        job["check_at"], job["flat"] = NOW.isoformat(), 1
        t.ok(not c.looping(job, NOW + dt.timedelta(minutes=21)), "quiet (waiting on a long test) is not a loop", "")
        Path(job["log"]).write_text(json.dumps({"message": {"id": "m1", "usage": {"output_tokens": 999999}}}) + "\n")
        job.update(check_at=NOW.isoformat(), check_size=0, check_work=c.work_signature(job), flat=0)
        t.ok("budget" in (c.looping(job, NOW + dt.timedelta(minutes=21)) or ""),
             "over diagnostic token budget with no evidence: change approach")
        w.task.write_text(w.task.read_text() + "\n## Facts found\nNew verified progress.\n", encoding="utf-8")
        with Path(job["log"]).open("a", encoding="utf-8") as f:
            f.write("another result\n")
        t.ok(not c.looping(job, NOW + dt.timedelta(minutes=42)),
             "meaningful evidence progress prevents token-budget termination")
        w.stop_all()

        w = World(tmp, "sameerr")
        w.start("ack")
        w.wait()
        job = w.jobs["demo"]
        private_error = "Boom: synthetic-private-stderr-marker"
        Path(job["log"] + ".err").write_text(private_error + "\n")
        w.d.completion._same_error("demo", job, 1, False, "error", NOW)
        w.d._procs.pop("demo")
        job["rc"] = 1
        w.d.completion.check(NOW + dt.timedelta(minutes=1))
        t.ok(any("SAME_ERROR" in e for e in w.events) and w.jobs["demo"]["agent"] != "claude",
             "the same error twice: another AI takes it", repr(w.events[-4:]))
        t.ok(private_error not in json.dumps(w.state) and private_error not in w.task.read_text(),
             "raw error text cannot enter watcher state or the task file")
        w.stop_all()

        # the same before there is a pull request, with the task file removed; also when the watcher restarted (no exit code)
        for label, code in (("goneerr", 1), ("goneunread", None)):
            w = World(tmp, label)
            w.start("ack")
            w.wait()
            job = w.jobs["demo"]
            Path(job["log"] + ".err").write_text("Boom: bad config\n")
            w.d.completion._same_error("demo", job, code, False, "error", NOW)
            w.d._procs.pop("demo")
            job["rc"] = code
            w.task.unlink()
            w.d._cloud_delivery = True
            w.d._open_prs = {}
            w.d.completion.check(NOW + dt.timedelta(minutes=1))
            t.ok(any("SAME_ERROR" in e for e in w.events) and "- Tried " in w.task.read_text(encoding="utf-8")
                 and w.jobs["demo"]["agent"] != "claude", "removing the task file hides no repeated error (%s)" % label, repr(w.events[-4:]))
            w.stop_all()

        # the same, but the job was sent to repair its open pull request
        for label, code in (("repairerr", 1), ("repairunread", None)):
            w = World(tmp, label)
            w.start("ack")
            w.wait()
            job = w.jobs["demo"]
            Path(job["log"] + ".err").write_text("Boom: bad config\n")
            w.d.completion._same_error("demo", job, code, False, "error", NOW)
            w.d._procs.pop("demo")
            job["rc"] = code
            w.task.unlink()                                # and it removed its task file: that is written again first
            w.d._cloud_delivery = True
            w.d._open_prs = {job["branch"]: {"mergeable": "CONFLICTING"}}
            w.d.completion.check(NOW + dt.timedelta(minutes=1))
            t.ok(any("SAME_ERROR" in e for e in w.events) and w.jobs["demo"]["agent"] != "claude",
                 "the same error twice on a red pull request: another AI repairs it (%s)" % label, repr(w.events[-4:]))
            w.stop_all()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # 9. a long task: planned once, one branch + task file per part, parts that depend wait
        import handoff_fields as HF
        import handoff_lease as L
        from limitwatch.planner import Planner, parse_plan
        w = World(tmp, "split")
        plan = ('Here is the plan:\n[{"slug":"parse","goal":"read the file","done":"test passes","tier":"simple","files":["a.py"]}'
                '\n{"slug":"show","goal":"show it","done":"page shows it","tier":"normal","after":["parse"]}]')
        asked = []
        planner = Planner(w.reg, w.repo, run_fn=lambda argv, cwd: (asked.append(argv), (0, plan))[1])
        who, parts = planner.plan("handoff/tasks/demo.md", ["claude"])
        made = planner.create("demo", parts, now=NOW)
        t.ok(who == "claude" and made == ["demo-parse", "demo-show"] and "--permission-mode" in asked[0],
             "one read-only planning call makes one task per part", repr((made, asked[0][:6])))
        body = _git(w.repo, "show", "origin/claude/demo-show:handoff/tasks/demo-show.md")
        t.ok("After: demo-parse" in body and "Queue: auto" in body and not HF.problems(body),
             "each part is pushed on its own branch with a valid task file", repr(HF.problems(body)))
        entries = [("demo-parse", L.Task("demo-parse", _git(w.repo, "show", "origin/claude/demo-parse:handoff/tasks/demo-parse.md")), {})]
        t.ok(not w.d.deps_met(L.Task("demo-show", body), entries), "a part waits for the part it needs", body[:200])
        w.mode.write_text("hang")
        w.d.auto_dispatch(NOW)
        t.ok("demo-parse" in w.jobs and "demo-show" not in w.jobs,
             "auto dispatch starts the first part only", repr((sorted(w.jobs), w.events[-4:])))
        w.stop_all()
        try:
            parse_plan('[{"slug":"x","goal":"g","done":"d","tier":"huge"}]', w.reg.tiers, 8)
            bad = False
        except ValueError:
            bad = True
        t.ok(bad, "a broken plan is refused, not queued", "")

        # An explicit user pause is honored even when a tracked worker ends.
        w = World(tmp, "paused")
        w.start("ack")
        w.wait()
        w.task.write_text(w.task.read_text().replace("Queue: auto", "Queue: paused"), encoding="utf-8")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(got == [] and "demo" not in w.jobs and "Queue: paused" in w.task.read_text(),
             "paused task never requeues after worker exit", repr(got))

        # A pushed implementation remains pending while its PR is open.
        w = World(tmp, "merge-pending")
        w.start("ack")
        w.wait()
        w.jobs["demo"]["tier"] = "normal"
        w.d._cloud_delivery = True
        exact = _git(w.repo, "rev-parse", "HEAD").strip()
        w.d._open_prs = {"claude/demo": {"number": 5, "headRefOid": exact, "mergeable": "MERGEABLE"}}
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(got == [] and w.jobs["demo"].get("awaiting_merge"),
             "open PR is tracked without redispatch or declaring done", repr(got))
        pr = w.d._open_prs["claude/demo"]
        pr["labels"] = {"nodes": [{"name": "auto-merge"}]}
        w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        pr["labels"]["nodes"].clear()
        w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(any(event.startswith("PR_PAUSED demo") for event in w.events), "removed opt-in pauses the tracked PR")
        orig_task = w.task.read_text(encoding="utf-8")
        w.task.write_text(orig_task.replace("Queue: auto", "Queue: paused"), encoding="utf-8")
        pr["mergeable"] = "CONFLICTING"
        got_paused = w.d.completion._follow_merge("demo", w.jobs["demo"], NOW + dt.timedelta(minutes=1), {})
        t.eq(got_paused, [], "paused task skips follow-merge repair on a conflicting PR")
        pr["mergeable"] = "MERGEABLE"
        w.task.write_text(orig_task, encoding="utf-8")
        w.d._merged_branches.add("claude/demo")
        w.d._merged_when["claude/demo"] = NOW - dt.timedelta(days=1)
        t.ok(not w.d.is_done(L.Task("demo", w.task.read_text())),
             "historical merge cannot complete a reopened branch")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=2))
        t.ok(got == [] and "demo" in w.jobs, "reopened PR remains tracked", repr(got))
        pr["headRefOid"] = "wrong"
        w.d.check_auto_jobs(NOW + dt.timedelta(minutes=2))
        t.eq(w.jobs["demo"].get("pr_head"), exact, "a polled remote-only head cannot replace the checkout proof")
        w.d._open_prs.clear()
        t.ok(not w.d.is_done(L.Task("demo", w.task.read_text())), "a queued task updated after an old merge remains runnable")
        t.ok(not w.d.job_merged(w.jobs["demo"]), "old merge does not complete a newer managed run")
        w.d._merged_when["claude/demo"] = NOW + dt.timedelta(minutes=2)
        pr = {"number": 5, "headRefName": "claude/demo", "headRefOid": "wrong", "baseRefName": "main",
              "mergedAt": NOW.isoformat(), "mergeCommit": {"oid": "squash"}, "isCrossRepository": False}
        with (patch("handoff_live.origin_slug", return_value="o/r"),
              patch("handoff_live.github", return_value=({"o/r": {"merged": {"nodes": []}}}, "")),
              patch("handoff_live.cloud_github") as lookup,
              patch("handoff_live.refs"),
              patch("handoff_live.task_copies", return_value={}) as copies_fn,
              patch("handoff_live.merged_files", return_value={}) as merged_files):
            lookup.return_value = ({}, "offline")
            w.d.discover_tasks(NOW)
            t.ok(any(e.startswith("PR_LOOKUP_ERROR [5]") for e in w.events), "failed exact lookup is reported")
            lookup.return_value = ({("o/r", 5): dict(pr, state="CLOSED")}, "")
            w.d.discover_tasks(NOW)
            w.d.discover_tasks(NOW)
            t.eq(sum(e.startswith("PR_CLOSED_UNMERGED demo") for e in w.events), 1,
                 "an unmerged closure stays pending and is reported once")
            lookup.return_value = ({("o/r", 5): pr}, "")
            copies_fn.return_value = {"demo": [{"branch": "claude/demo", "text": TASK, "at": NOW, "where": "origin/claude/demo"}]}
            found_tasks = w.d.discover_tasks(NOW)
            t.eq(merged_files.call_args.args[2]["merged"]["nodes"], [pr],
                 "old tracked PR proof also supplies the merge-tree blob lookup")
            t.contains(found_tasks[0][2].get("unsure", ""), "differs from the merge",
                       "discover_tasks marks a copy unsure when the exact merge blob is missing or differs")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=3))
        t.ok(got == [] and "demo" in w.jobs, "a merge of a different head cannot complete the tracked PR")
        w.d._open_prs.clear()
        with patch.object(w.d, "is_done", return_value=True):
            w.d.completion._check_ended("demo", w.jobs["demo"], 0, NOW + dt.timedelta(minutes=3), {})
        t.ok("demo" in w.jobs, "an ended tracked run cannot fall back to task-level merge evidence")
        (w.repo / "repair.py").write_text("fixed = True\n")
        _git(w.repo, "add", "repair.py")
        _git(w.repo, "commit", "-qm", "repair")
        repair_head = _git(w.repo, "rev-parse", "HEAD").strip()
        pr["headRefOid"] = repair_head
        with patch.object(w.d, "_default_git", side_effect=FileNotFoundError):
            t.ok(not w.d.job_merged(w.jobs["demo"]), "missing worktree leaves a different merged head pending")
        t.ok(w.d.job_merged(w.jobs["demo"]), "the tracked PR can merge a repaired checkout head before polling")
        legacy = dict(w.jobs["demo"], pr_number=None, pr_head=None)
        t.ok(w.d.job_merged(legacy), "a legacy run can prove its unique exact checkout head")
        pr["headRefOid"] = exact
        w.d._open_prs["claude/demo"] = {"number": 6, "headRefOid": "new-task"}
        t.ok(not w.d.job_merged(w.jobs["demo"]),
             "an earlier merged PR head cannot complete a job after the worker commits an unmerged repair")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=3))
        t.ok(got == [] and "demo" in w.jobs,
             "job stays pending until merge evidence covers the committed repair head", repr(got))
        pr["headRefOid"] = repair_head
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=3))
        t.ok(got == [] and "demo" not in w.jobs,
             "exact merged proof covering the repair head completes the tracked PR even with a newer PR on the branch", repr(got))

        w = World(tmp, "merge-pending-limit")
        w.task.write_text(w.task.read_text() + "\n## File status\n| File | Change | State | Verification | Commit |\n"
                          "| half.py | owned edit | modified | not run | uncommitted |\n", encoding="utf-8")
        w.start("ack", "gemini")
        w.wait()
        job = w.jobs["demo"]
        (w.repo / "half.py").write_text("half = 1\n")
        Path(job["log"] + ".err").write_text("usage limit\n")
        w.d._procs.pop("demo")
        job["rc"] = 1
        w.d._cloud_delivery = True
        w.d._open_prs = {job["branch"]: {"mergeable": "MERGEABLE"}}
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        saved = w.d.completion.checkpoints.load("demo") or {}
        t.ok(got == [] and job.get("awaiting_merge") and w.state.get("limited", {}).get("gemini")
             and saved.get("stop_reason") == "LIMIT_HIT"
             and _git(w.repo, "show", "origin/claude/demo:half.py").strip() == "half = 1",
             "quota exit pushes owned work and marks the provider limited before following the open PR", repr(got))

        job.update(pr_number=5, pr_head="exact", saw_auto_merge=True)

        def replace_job(*args, **kwargs):
            w.jobs["demo"] = {"tier": job["tier"]}
            return True

        with (patch.object(w.d.completion, "_free", return_value=True),
              patch.object(w.d, "_requeue_task", return_value=True),
              patch.object(w.d, "is_done", return_value=False),
              patch.object(w.d, "_dispatch_task", side_effect=replace_job)):
            w.d.completion._start_next("demo", job, "gemini", NOW + dt.timedelta(minutes=2), {}, "REPAIR_PR")
        current = w.jobs["demo"]
        t.ok(current is not job and (current.get("pr_number"), current.get("pr_head"),
                                     current.get("saw_auto_merge")) == (5, "exact", True),
             "a replacement repair job retains PR identity and the explicit opt-in")


        # A model that has never attempted the strongest tier may be quota-limited.
        # Wait and resume it automatically; never declare the task exhausted.
        w = World(tmp, "untried-limit")
        w.start("ack", agent="claude")
        w.wait()
        job = w.jobs["demo"]
        job.update(tier="architect", strikes=w.d.completion.max_no_progress - 1,
                   hard_failed=["codex", "claude_agy"])
        w.state["limited"] = {"gemini": (NOW + dt.timedelta(hours=1)).isoformat()}
        got = w.d.completion._again("demo", job, NOW + dt.timedelta(minutes=1), None, False)
        t.ok(got == [] and w.jobs["demo"].get("waiting") and "Queue: auto" in w.task.read_text(),
             "untried strongest provider's quota limit preserves the queue", repr(got))
        w.state["limited"].clear()
        w.mode.write_text("work")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(hours=2))
        t.ok(got and got[0][2] == "gemini", "untried provider takes over when its quota returns", repr(got))
        w.wait()
        w.d.check_auto_jobs(NOW + dt.timedelta(hours=2, minutes=1))
        t.ok("demo" not in w.jobs, "recovered provider completes the tracked task")
        w.stop_all()

        # The board may have a newer explicit release in main while the previous
        # branch still has a clean, expired owner's task copy.
        w = World(tmp, "newer-queue")
        old = L.claim(w.task.read_text(), "claude", NOW - dt.timedelta(hours=2), "old", 30)
        w.task.write_text(old, encoding="utf-8")
        _git(w.repo, "add", "handoff/tasks/demo.md")
        _git(w.repo, "commit", "-qm", "old task owner")
        _git(w.repo, "push", "-q", "origin", "HEAD")
        newer = L.set_field(L.release(old, NOW), "Queue", "auto")
        newer += "\n## Facts found\nNew handover evidence.\n"
        authority = L.Task("demo", newer)
        w.mode.write_text("work")
        proc = w.d._dispatch_task(w.task, authority, "gemini", "hard", NOW, w.jobs, {}, cwd=w.repo,
                                  branch="claude/demo")
        t.ok(proc is not None, "newer explicit release authorizes the managed launch", repr(w.events[-3:]))
        w.wait()
        t.ok("New handover evidence." in w.task.read_text(), "newest queued task evidence is retained")

        # A reported account limit transfers a managed project immediately;
        # neither a new user instruction nor a provider quota estimate is needed.
        w = World(tmp, "reported-limit")
        first = w.start("hang", agent="gemini")
        w.state["limited"] = {"gemini": (NOW + dt.timedelta(hours=2)).isoformat()}
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(first.poll() is not None and got and got[0][0] == "handoff" and got[0][2] != "gemini",
             "managed project transfers when its provider reports a limit", repr(got))
        t.ok("Queue: auto" in w.task.read_text() and "Kind: project" in w.task.read_text(),
             "managed project remains registered across provider handoff")
        w.stop_all()


    cfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
    for name in ("gemini", "gemini_argon"):
        for action in ("start", "resume"):
            argv = cfg["providers"][name][action]["argv"]
            t.ok(any("gemini_dispatch.py" in arg for arg in argv),
                 f"{name} limit {action} runs through agy", repr(argv))
            t.ok("--skip-permissions" in argv,
                 f"{name} managed headless {action} enables authorized bypass", repr(argv))
    jobs_py = (F.CODE / "tools" / "limitwatch" / "jobs.py").read_text(encoding="utf-8")
    t.ok("_resolve_exe(argv[0])" in jobs_py, "limit jobs find CLIs outside PATH too", "jobs.py")

    import io
    sys.path.insert(0, str(F.CODE / "tools"))
    import gemini_dispatch as GD
    out_buf, err_buf = io.StringIO(), io.StringIO()
    denied_rc = GD.run_agy(
        [sys.executable, "-c",
         'import sys; print("start"); sys.stderr.write("jetski: no output produced — a tool required the \\"command\\" permission that headless mode cannot prompt for, so it was auto-denied.\\n")'],
        str(F.CODE),
        out_stream=out_buf,
        err_stream=err_buf,
    )
    t.ok(denied_rc == 1 and "start" in out_buf.getvalue() and "auto-denied" in err_buf.getvalue(),
         "gemini_dispatch turns agy auto-denied exit 0 into failure while streaming logs",
         repr((denied_rc, out_buf.getvalue(), err_buf.getvalue())))
    ok_out, ok_err = io.StringIO(), io.StringIO()
    ok_rc = GD.run_agy([sys.executable, "-c", 'print("ok")'], str(F.CODE), out_stream=ok_out, err_stream=ok_err)
    t.ok(ok_rc == 0 and "ok" in ok_out.getvalue(), "gemini_dispatch preserves exit 0 on normal output", repr((ok_rc, ok_out.getvalue())))
