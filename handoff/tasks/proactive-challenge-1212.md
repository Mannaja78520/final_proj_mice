# Require proactive honest challenge

Owner: codex
Conversation: 01a26a0c-c598-7033-8fe3-6858b1af46c2
Lease-until: 2026-12-12 19:50 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 19:05 +0700
Branch: codex/proactive-challenge-1212
Last commit: -
Plan: -

## Goal
User asks for a permanent shared rule to proactively challenge their assumptions and proposals, without waiting to be prompted.

## Doing now
Update existing shared rule sources and regenerate rule files, preserving autonomy for routine reversible choices.

## File status
Baseline: b7343453

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/proactive-challenge-1212.md` | Task handoff | modified | changed QC pending | uncommitted |
| `docs/ai_rules/start_here.md` | Proactive challenge rule | pending | not run | uncommitted |
| `docs/ai_rules/brief_style.md` | Brief rule parity | pending | not run | uncommitted |

## Facts found
- Existing start_here.md requires disagreement when wrong or risky but does not require proactive examination or questioning of consequential unresolved tradeoffs.
- workflow_plan_qc.md limits questions for reversible choices; preserve this default while providing explicit grounds to ask about consequential user preferences.

## Done
- Established isolated worktree and task.

## Next
1. Update rule sources, build generated rules, run changed QC, push and open PR with auto-merge.

## Blocked
- Nothing.
