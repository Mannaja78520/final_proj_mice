# Preserve decisions and sources per task

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Conversation: 01a26e31-fe3d-7460-807d-74fac07b322c
Lease-until: 2026-12-13 14:51 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 14:06 +0700
Branch: codex/task-decisions-1213
Last commit: -
Plan: -

## Goal
Preserve each task's agreed requirements, decisions, sources and unresolved questions; prevent repeated questions.

## Doing now
Inspect the existing task template and shared rules, then add a compact decision record and source-aware question rule.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 901e8cf3

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/task-decisions-1213.md` | Track task | uncommitted | not run | uncommitted |

## Facts found
- User wants decisions attached to each task with sources; latest user instruction wins. Do not copy private chat text to public repo.

## Done
- Created separate worktree from origin/main; located the original Inkling conversation.

## Next
1. Inspect agents system header and task template; implement the shared rule and template.

## Blocked
- Nothing.
