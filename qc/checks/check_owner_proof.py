"""AI Watch takes a task over only when the process that held it is really gone (user 2026-12-23).

Uses real processes, not a replaced `owner_stopped`: a small "AI" program holds a lease through
a command it runs, then is killed. Every unclear case must stay "not proven".
"""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "AI Watch: a task is taken over only when its former process is proven gone"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
PY = getattr(sys, "_base_executable", None) or sys.executable       # no venv launcher in between
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ENV = dict(os.environ, PYTHONPATH=os.pathsep.join([str(F.CODE / "tools")] + [p for p in sys.path if p]))
NOTE = "import sys;from limitwatch import owner_proof as o;o.note_lease(*sys.argv[1:5])"
AI = ("import subprocess,sys;w=getattr(subprocess,'CREATE_NO_WINDOW',0);"
      "subprocess.run([sys.executable,'-c',sys.argv[1]]+sys.argv[2:6],creationflags=w,check=True);"
      "c=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'],creationflags=w) if sys.argv[6]=='child' else None;"
      "print(c.pid if c else 0,flush=True);sys.stdin.read()")


def _ai(root, task, owner, lease, child=""):
    p = subprocess.Popen([PY, "-c", AI, NOTE, str(root), task, owner, lease, child or "none"], env=ENV, text=True,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, creationflags=NO_WINDOW)
    return p, int(p.stdout.readline() or 0)


def _end(p):
    p.kill()
    p.wait(10)
    p.stdin.close()
    p.stdout.close()


def run(t):
    try:
        import psutil
    except ImportError:
        return t.skip("psutil is not installed")
    from limitwatch import owner_proof as O
    lease = "2026-12-02 10:30 +0700"
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "config").mkdir()
        (root / "config" / "ai_agents.json").write_text(json.dumps(
            {"agents": {"demo": {"process_names": [Path(PY).stem.lower()]}}}), encoding="utf-8")

        t.ok(not O.stopped(root, "none", "claude", lease)[0], "no record is not proof", "")
        ai, _ = _ai(root, "one", "claude", lease)
        rec = O.read(root, "one") or {}
        t.ok([p for p, _ in rec.get("procs", [])] == [ai.pid], "claim records the AI process above the command", repr(rec))
        t.ok(not O.stopped(root, "one", "claude", lease)[0], "a running AI is not stopped", "")
        _end(ai)
        ok, why = O.stopped(root, "one", "claude", lease)
        t.ok(ok, "a killed AI is proven stopped", why)
        t.ok(not O.stopped(root, "one", "codex", lease)[0], "another owner is not proven by this record", "")
        t.ok(not O.stopped(root, "one", "claude", "2026-12-02 11:30 +0700")[0], "a newer lease is not proven by an old record", "")
        O._write(root, "pc", dict(rec, machine="another-pc"))
        t.ok(not O.stopped(root, "pc", "claude", lease)[0], "a task held on another PC is not proven", "")
        me = psutil.Process()
        O._write(root, "reused", dict(rec, procs=[[me.pid, me.create_time() - 500]]))
        O._write(root, "unsure", dict(rec, procs=[[me.pid, None]]))
        t.ok(O._state(psutil, me.pid, me.create_time() - 500) == "gone", "a reused pid is not the old process", "")
        t.ok(not O.stopped(root, "unsure", "claude", lease)[0], "a process with no start time is not proven", "")

        ai, child = _ai(root, "kid", "claude", lease, "child")
        _end(ai)
        t.ok(not O.stopped(root, "kid", "claude", lease)[0], "a child that still runs blocks the takeover", "")
        psutil.Process(child).kill()
        psutil.wait_procs([psutil.Process(child)] if psutil.pid_exists(child) else [], 10)
        t.ok(O.stopped(root, "kid", "claude", lease)[0], "after the child ends the stop is proven", "")
        _dispatcher(t, root, O)


def _dispatcher(t, root, O):
    from check_ai_watch_lease import FakeProc, _make_git, _task_text
    from limitwatch.agents import AgentRegistry
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger
    from limitwatch.reset_time import ResetClock
    import handoff_lease as L
    now = dt.datetime.now().astimezone().replace(second=0, microsecond=0)
    lease = L.stamp(now - dt.timedelta(minutes=5))
    tasks = root / "handoff" / "tasks"
    tasks.mkdir(parents=True)
    path, sent, events = tasks / "demo.md", [], []
    text = _task_text(owner="claude", conv="x", lease=lease, updated=L.stamp(now - dt.timedelta(minutes=65)))
    path.write_text(text, encoding="utf-8")
    reg = AgentRegistry(json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8")))
    reg.enabled = lambda agent: True
    pinger = AgentPinger(reg, ResetClock({"default_timezone": "+07:00"}), root, {}, now=lambda: now,
                         popen_fn=lambda a, **k: FakeProc(0, "ok"), event_fn=events.append)
    git, _ = _make_git(set(), [True])
    disp = LeaseDispatcher(reg, pinger, root, pinger.state, now=lambda: now, git_fn=git, event_fn=events.append,
                           popen_fn=lambda a, **k: sent.append(list(a)) or FakeProc(0, ""), session_alive_fn=lambda c: False)
    ai, _ = _ai(root, "demo", "claude", lease)
    disp.tick()
    t.ok(not sent and path.read_text(encoding="utf-8") == text, "a running owner keeps its task after the lease ends", repr(events[-2:]))
    _end(ai)
    path.write_text(text.replace("Tier: normal", "Tier: normal\nKind: rules"), encoding="utf-8")
    disp.tick()
    t.ok(not sent, "rule work is never taken over by itself", repr(events[-2:]))
    path.write_text(text, encoding="utf-8")
    acts = disp.tick()
    owner = L.Task("demo", path.read_text(encoding="utf-8")).owner
    t.ok(acts == [("reassign", "demo")] and len(sent) == 1 and owner == "claude:ai-watch",
         "after the owner dies the task continues once, with the same free AI first", repr((acts, owner, events[-3:])))
    disp.tick()
    t.ok(len(sent) == 1, "the next pass does not start a second worker", repr(sent))
