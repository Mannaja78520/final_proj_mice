"""Verify minimal reviewer context builder: diff + task/rules pointers only, bounded size."""
import datetime as dt
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Minimal reviewer brief stays bounded and excludes chat/logs"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
BKK = dt.timezone(dt.timedelta(hours=7))


def _git(cwd, *args):
    subprocess.run(
        ["git"] + list(args),
        cwd=str(cwd), capture_output=True, text=True, check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def run(t):
    import handoff_lease as L
    from limitwatch.agents import AgentRegistry
    from limitwatch.brief import build_review_brief
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.pinger import AgentPinger
    from limitwatch.reset_time import ResetClock

    with tempfile.TemporaryDirectory(prefix="qc_brief_") as d:
        repo = Path(d)
        _git(repo, "init")
        _git(repo, "config", "user.email", "qc@example.com")
        _git(repo, "config", "user.name", "QC")

        (repo / "app.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
        (repo / "chat.log").write_text("SECRET_FULL_CHAT_LOG_SHOULD_NOT_APPEAR\n" * 20, encoding="utf-8")
        _git(repo, "add", "app.py", "chat.log")
        _git(repo, "commit", "-m", "init")

        task_rel = "handoff/tasks/demo-review.md"
        (repo / "handoff" / "tasks").mkdir(parents=True)
        (repo / task_rel).write_text(
            "# Demo review\n\nOwner: \nStatus: open\nRole: reviewer\nWritten-by: claude\n\n## Goal\nCheck add()\n",
            encoding="utf-8",
        )
        (repo / "app.py").write_text("def add(a, b):\n    return a + b + 1\n", encoding="utf-8")
        _git(repo, "add", task_rel, "app.py")
        _git(repo, "commit", "-m", "change add")

        brief = build_review_brief(repo, task_rel, base_ref="HEAD~1", max_chars=2000)
        text = brief["text"]
        t.ok(brief["chars"] == len(text) <= 2000, "brief respects max_chars cap", str(brief["chars"]))
        t.ok("AI_RULES.md" in text and "HANDOFF.md" in text, "brief includes rules pointers")
        t.ok(task_rel in text and "Check add()" in text, "brief includes task file pointer and goal")
        t.ok("app.py" in brief["files"] and "return a + b + 1" in text, "brief includes diff and changed file")
        t.ok("SECRET_FULL_CHAT_LOG_SHOULD_NOT_APPEAR" not in text, "brief excludes unrelated logs")

        # Oversized diff must still stay strictly under max_chars
        huge_diff = "diff --git a/big.py b/big.py\n+++ b/big.py\n" + ("+x = 1\n" * 2000)
        capped = build_review_brief(repo, task_rel, max_chars=800, diff_text=huge_diff)
        t.ok(len(capped["text"]) <= 800, "oversized diff is capped at max_chars", str(len(capped["text"])))
        t.eq(capped["truncated"], True, "oversized diff marks truncated=True")
        t.eq(capped["files"], ["big.py"], "changed files parsed from diff_text")

        # LeaseDispatcher.task_prompt attaches minimal brief + logs size for Role: reviewer
        cfg = F.agents_any_work()
        reg = AgentRegistry(cfg)
        events = []
        state = {"auto_jobs": {}, "limited": {}, "ping": {}}
        disp = LeaseDispatcher(
            reg, AgentPinger(reg, ResetClock(cfg), repo, state),
            repo, state, event_fn=events.append,
        )
        task = L.Task("demo-review", (repo / task_rel).read_text(encoding="utf-8"))
        prompt = disp.task_prompt("fresh_resume", task, brief_cwd=repo, task="demo-review",
                                  task_file=task_rel, board_line="demo-review", agent="codex", head="HEAD")
        t.ok("Rules pointers: AI_RULES.md, HANDOFF.md" in prompt, "reviewer prompt carries minimal brief")
        t.ok(any(e.startswith("REVIEW_BRIEF demo-review:") for e in events), "reviewer brief size is logged", str(events))
