# Reconcile merged tasks and block unsafe auto-merge

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270101192157
Lease-until: 2027-01-01 20:06 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 19:21 +0700
Branch: claude/ai-watch-merge-reconciliation
Last commit: -
Plan: A53-8

## Goal
Reconcile merged tasks and block unsafe auto-merge.

## Requirements and decisions
- User chat 2027-01-01, approved fix: Distinguish known merged delivery from closeout paperwork and clear stale merge-wait tracking only with exact GitHub commit/branch evidence. Audit old merged entries read-only first; archive eligible ones while preserving ownership/history and respecting pauses. Keep auto-merge inactive for conflicts or failed required checks, and only restore readiness after a repaired exact head passes required QC and applicable review.
- Hard because changes affect several managed task transitions. Keep unrelated tasks and providers scoped. Compare fixed fixtures, no paid worker trials solely for measurement.

## Plan
1. Fetch and reconcile the live lease and origin baseline. Trace the affected state machine and independent entry points, record concrete file ownership before editing, and get independent plan review.
2. Trace #767/#777 and current board counters through merge workflow, review gate and task closure. For historical 49 candidates classify exact merge proof, pending ancillary delivery, missing/ambiguous evidence and already clean. Prove idempotence and no loop producing new closeout work or overwriting live work. Review existing conflict timeout and ensure CI for the exact new head. #764 and #766 are repaired in their own tasks, not in this PR.
3. Prove the regression with scoped checks and mutation, update one changelog entry, run changed QC, open a draft with auto-merge and follow exact-head independent review and GitHub QC through verified merge.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/ai-watch-merge-reconciliation.md | User requirements, plan and acceptance | recorded | live board | uncommitted |

## Next
1. Claim managed worktree, collect exact evidence and fill owned source/test paths.
