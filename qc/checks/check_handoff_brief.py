"""Verify tools/handoff_brief.py builds a bounded brief with task, memory, and subsystem checks."""
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "handoff_brief builds bounded task + memory + subsystem briefs"


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import handoff_brief as B

    with tempfile.TemporaryDirectory() as tmp:
        task_file = Path(tmp) / "sample-task.md"
        task_file.write_text(
            "# Sample\n"
            "Status: doing\n"
            "Tier: normal\n\n"
            "## Goal\n"
            "Improve tools/handoff.py brief output.\n\n"
            "## Doing now\n"
            "- Building brief helper\n\n"
            "## Next\n"
            "- Run QC\n\n"
            "## File status\n"
            "| File | Change | State | Verification | Commit |\n"
            "|---|---|---|---|---|\n"
            "| tools/handoff.py | add brief | uncommitted | not run | - |\n",
            encoding="utf-8",
        )
        brief = B.build_task_brief(F.CODE, task_file, max_chars=2400)
        t.ok("# Brief: sample-task" in brief, "brief header present", brief[:120])
        t.ok("## Goal" in brief and "tools/handoff.py" in brief, "goal and file included", brief[:200])
        t.ok("agents" in brief and "docs/systems/agents.md" in brief, "subsystem owner included", brief)
        t.ok(len(brief) <= 2400, "brief respects max_chars", "len=%d" % len(brief))
