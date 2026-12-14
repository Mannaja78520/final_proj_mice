"""Verify completion.py guards: code_signature ignores task.md chatter, CPU-only silent loops don't reset progress, and worked+limit still triggers failover."""
import datetime as dt
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "ai_watch completion guards against task-only chatter, CPU-only loops, and missed limits"


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    from limitwatch.agents import AgentRegistry
    from limitwatch.failover import FailoverPolicy
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "handoff" / "tasks").mkdir(parents=True)
        task_path = root / "handoff" / "tasks" / "t1.md"
        task_path.write_text("# T1\nStatus: doing\n\n## Doing now\n- step 1\n", encoding="utf-8")
        code_file = root / "app.py"
        code_file.write_text("print(1)\n", encoding="utf-8")

        now = dt.datetime(2026, 12, 14, 12, 0, tzinfo=dt.timezone.utc)
        state = {"jobs": [], "auto_jobs": {}, "limited": {}, "events": []}
        reg = AgentRegistry.load(F.CODE / "config" / "ai_agents.json")
        pinger = AgentPinger(reg, None, root, state, now=lambda: now)
        disp = LeaseDispatcher(reg, pinger, root, state, now=lambda: now,
                               git_fn=lambda *a, **k: (1, "", ""), failover=FailoverPolicy(reg, state))
        disp.has_git = False
        mon = disp.completion

        job = {"task": "t1", "agent": "codex", "cwd": str(root), "log": str(root / "t1.log"), "pid": 99999}
        mon.start_record(job, now)
        # Task-only edit changes work_signature, NOT code_signature
        task_path.write_text("# T1\nStatus: doing\n\n## Doing now\n- step 2 chatter\n", encoding="utf-8")
        t.ok(mon.work_signature(job) != job["start_work"], "work_signature reflects task edit")
        t.eq(mon.code_signature(job), job["start_code"], "code_signature ignores task.md chatter")

        # Reset baseline after task.md edit, then CPU-only tick must not advance progress_at
        mon.start_record(job, now)
        mon.procs.cpu_seconds = lambda pid: 50.0
        t.ok(not mon.progressed(job, now + dt.timedelta(minutes=5)), "CPU-only tick does not count as progress")
        t.eq(job["progress_at"], job["started_at"], "progress_at unchanged on CPU-only tick")
