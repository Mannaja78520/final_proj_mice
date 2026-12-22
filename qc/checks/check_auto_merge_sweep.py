"""Auto-merge does not depend on one GitHub event type.

Regression 2026-12-03: from 03:48 UTC every pull_request_target run of
.github/workflows/auto-merge.yml ended in startup_failure with 0 jobs, so a PR
labelled auto-merge after CI went green (PR #344) was never merged. The run page said
GitHub now restricts pull_request_target on public repositories by default, so the
trigger is gone (it only produced failed runs) and must not come back.
Fix: a 10-minute schedule + manual run sweep every open labelled PR through the
same checks (owner label, required checks green, head sha pinned). The sweep must
not comment on a refused merge, or it would post every 10 minutes.
"""
import re

import qc as F

AREA = "tools"
TITLE = "Auto-merge sweeps labelled PRs on a timer, without comment spam"
SLOW = False


def run(t):
    text = (F.CODE / ".github" / "workflows" / "auto-merge.yml").read_text(encoding="utf-8")
    on = text.split("\npermissions:")[0]
    t.ok(re.search(r"\n  schedule:\n    - cron: '[^']+'", on) is not None, "workflow has a schedule trigger", on[-300:])
    t.ok("\n  workflow_dispatch:" in on, "workflow can be run by hand", on[-300:])
    t.ok("\n  pull_request_target:" not in on, "no pull_request_target trigger (blocked on public repos)", on[-400:])
    t.ok("\n  workflow_run:" in on, "CI finishing still triggers a merge at once", on[-300:])
    t.ok("group: auto-merge-sweep" in text, "all auto-merge runs share one concurrency group", "")
    m = re.search(r"else if \(SWEEP\) \{(.*?)\} else \{", text, re.S)
    t.ok(m is not None and "l.name === LABEL" in m.group(1), "sweep picks only PRs with the auto-merge label",
         m.group(1) if m else "no sweep branch")
    t.ok("const SWEEP = context.eventName === 'schedule' || context.eventName === 'workflow_dispatch'" in text,
         "SWEEP is true for schedule and manual runs", "")
    refuse = text.split("merge refused")[1].split("createComment")[0] if "merge refused" in text else ""
    t.ok("if (SWEEP) continue" in refuse, "sweep does not comment on a refused merge", refuse)
    t.ok("sha: pr.head.sha" in text, "merge stays pinned to the checked head sha", "")
