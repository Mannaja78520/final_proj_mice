# Stop repeated blocked task handoffs and questions

Owner: codex
Updated: 2026-12-12 09:31 +0700
Conversation: prasan-repeat-1212
Lease-until: 2026-12-12 10:16 +0700
Status: doing
Branch: codex/prasan-repeat-1212

## Goal
Stop repeated confirmation prompts and redispatch of tasks awaiting a person. Phase 2b and 3 remain unanswered.

## Doing now
Fix blocked task handoffs and preserve a waiting reason across release; cover dispatch and handoff regressions. User approved phase 2b rename and phase 3 when machine is free; do not interfere with its live lease.

## File status
Baseline: 60763c54

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-repeat-1212.md` | Record investigation | uncommitted | not run | uncommitted |

## Facts found
- tools/handoff_lease.py release resets Status to doing; ai-watch brief.find_tasks selects blocked tasks from transcripts and brief.open_tasks excludes only done.
- User wants waiting reasons including person versus work that can continue.
- ai-watch events repeatedly dispatch mice-ids-1210 despite BLOCKED events.
- The user has not answered phases 2b and 3.

## Done
- Read relevant rules and logs; created isolated worktree.

## Next
1. Trace blocked task dispatch and Prasan confirmation prompts.

## Blocked
- Nothing.
