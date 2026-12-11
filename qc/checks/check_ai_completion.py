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
from pathlib import Path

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
    return subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, check=True).stdout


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
            for sec in ("dispatch", "fresh_dispatch", "tier_dispatch"):
                spec[sec] = {"argv": ["{python}", str(fake), str(self.mode), "{prompt}"]}
        self.state, self.events = {}, []
        self.reg = AgentRegistry(cfg)
        self.pinger = AgentPinger(self.reg, ResetClock({}), self.repo, self.state)
        self.d = LeaseDispatcher(self.reg, self.pinger, self.repo, self.state, event_fn=self.events.append)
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
    from limitwatch.quota import AgentQuota, QuotaBucket

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # 1. an AI that only answers and exits is not "done": sent again, then another AI, then give up
        w = World(tmp, "ack")
        w.start("ack")
        w.wait()
        log = Path(w.jobs["demo"]["log"])
        t.ok("received" in log.read_text(), "the AI's own output is kept in its job log", log.read_text()[:100])
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(got and got[0][0] == "failover" and got[0][2] != "claude" and "demo" in w.jobs,
             "answered and exited without work: sent again to another AI", repr(got))
        for i in range(2, 6):
            w.wait()
            got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=i))
            if got and got[0][0] == "gave_up":
                break
        body = w.task.read_text()
        t.ok(got and got[0][0] == "gave_up" and "demo" not in w.jobs and "Queue: auto" not in body and "gave up" in body,
             "three rounds with no work: it stops and says so in the task file", repr((got, body[:300])))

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

        # 4. near the limit: stop, keep the work, hand to the next AI
        w = World(tmp, "limit")
        (w.repo / "kept.py").write_text("a = 1\n")
        _git(w.repo, "add", "kept.py")
        _git(w.repo, "commit", "-qm", "kept")
        first = w.start("hang", agent="gemini")
        (w.repo / "kept.py").write_text("a = 2\n")
        w.mode.write_text("hang")
        reset = NOW + dt.timedelta(hours=2)
        low = {"gemini": AgentQuota("gemini", status="ok", buckets=[QuotaBucket("5h", 5, reset)], observed_at=NOW)}
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1), quotas=low)
        subjects = _git(w.repo, "log", "--format=%s", "-5")
        t.ok(first.poll() is not None and got and got[0][0] == "handoff" and got[0][2] != "gemini",
             "under handoff_left_percent: stopped and handed to another AI", repr((got, w.events[-4:])))
        t.ok("WIP: gemini" in subjects and _git(w.repo, "show", "HEAD~1:kept.py") == "a = 2\n",
             "its unfinished edit is committed before the hand-over", subjects)
        w.stop_all()

        # 5. every AI limited: the job waits, then starts by itself after the reset
        w = World(tmp, "wait")
        w.start("ack")
        w.wait()
        far = (dt.datetime.now(BKK) + dt.timedelta(days=3650)).isoformat()
        w.state["limited"] = {a: far for a in ("claude", "codex", "gemini")}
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
        w.task.write_text(held, newline="\n")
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
        subjects = _git(w.repo, "log", "--format=%s", "-6")
        t.ok(got and got[0][0] == "takeover" and got[0][2] == "codex" and "WIP: gemini" in subjects,
             "owner hit its limit mid-task: its edit is saved and the receiver takes over", repr((got, subjects, w.events[-4:])))
        w.wait()

        w = World(tmp, "released")
        w.d.completion.request({"task": "demo", "agent": "codex", "tier": "hard", "at": NOW.isoformat(),
                                "cwd": str(w.repo), "branch": "claude/demo", "log": ""})
        w.mode.write_text("work")
        got = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
        t.ok(got and got[0][2] == "codex", "lease released: the waiting order is sent", repr(got))
        w.wait()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # 9. a long task: planned once, one branch + task file per part, parts that depend wait
        import handoff_fields as HF
        import handoff_lease as L
        from limitwatch.planner import Planner, parse_plan
        w = World(tmp, "split")
        plan = ('Here is the plan:\n[{"slug":"parse","goal":"read the file","done":"test passes","tier":"simple","files":["a.py"]},'
                '\n{"slug":"show","goal":"show it","done":"page shows it","tier":"normal","after":["parse"]}]')
        asked = []
        planner = Planner(w.reg, w.repo, run_fn=lambda argv: (asked.append(argv), (0, plan))[1])
        who, parts = planner.plan("handoff/tasks/demo.md", ["claude"])
        made = planner.create("demo", parts, now=NOW)
        t.ok(who == "claude" and made == ["demo-parse", "demo-show"] and "--permission-mode" in asked[0],
             "one read-only planning call makes one task per part", repr((made, asked[0][:6])))
        body = _git(w.repo, "show", "origin/claude/demo-show:handoff/tasks/demo-show.md")
        t.ok("After: demo-parse" in body and "Queue: auto" in body and not HF.problems(body),
             "each part is pushed on its own branch with a valid task file", repr(HF.problems(body)))
        entries = [("demo-parse", L.Task("demo-parse", _git(w.repo, "show", "origin/claude/demo-parse:handoff/tasks/demo-parse.md")), {})]
        t.ok(not w.d.deps_met(L.Task("demo-show", body), entries), "a part waits for the part it needs", body[:200])
        try:
            parse_plan('[{"slug":"x","goal":"g","done":"d","tier":"huge"}]', w.reg.tiers, 8)
            bad = False
        except ValueError:
            bad = True
        t.ok(bad, "a broken plan is refused, not queued", "")

    cfg = json.loads((F.CODE / "config" / "ai_watch.json").read_text(encoding="utf-8"))
    for name in ("gemini", "gemini_argon"):
        argv = " ".join(cfg["providers"][name]["start"]["argv"])
        t.ok("gemini_dispatch.py" in argv, name + " limit handoff runs through agy, not the logged-out gemini CLI", argv)
    jobs_py = (F.CODE / "tools" / "limitwatch" / "jobs.py").read_text(encoding="utf-8")
    t.ok("_resolve_exe(argv[0])" in jobs_py, "limit jobs find CLIs outside PATH too", "jobs.py")
