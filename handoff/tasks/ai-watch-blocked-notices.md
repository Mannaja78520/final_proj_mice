# Surface blocked tasks and show consistent provider readiness

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270101120657
Lease-until: 2027-01-01 12:51 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 12:06 +0700
Branch: claude/ai-watch-blocked-notices
Last commit: -
Plan: A53-7

## Goal
Surface blocked tasks and show consistent provider readiness.

## Requirements and decisions
- User chat 2027-01-01, approved fix: Send each actual person blocker through an existing authorized local board/chat notification surface with task link, concrete decision, blocked step and evidence. Deduplicate and never resend a writer on a still-unresolved person gate. Other eligible and independent tasks continue. Eliminate contradictory readiness by reporting quota recovery, enabled state, active slots and task fit separately. Use already-authorized access; do not bypass safety or approval checks.
- Hard because changes affect several managed task transitions. Keep unrelated tasks and providers scoped. Compare fixed fixtures, no paid worker trials solely for measurement.

## Plan
1. Fetch and reconcile the live lease and origin baseline. Trace the affected state machine and independent entry points, record concrete file ownership before editing, and get independent plan review.
2. Replay tech-room-1224 and a permission-limited job; a true person gate emits one actionable notice and does not consume four launches. Trace canonical blocked status, checkpoint, watchers, board, provider quota and formatters; prove pre-fix behavior. Test available provider with no weighted slots, independent job progressing while another waits, and lost-owner records. Reuse existing local notification channel; verify an actual event arrives and never expose protected payloads.
3. Prove the regression with scoped checks and mutation, update one changelog entry, run changed QC, open a draft with auto-merge and follow exact-head independent review and GitHub QC through verified merge.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/ai-watch-blocked-notices.md | User requirements, plan and acceptance | recorded | live board | uncommitted |

## Next
1. Claim managed worktree, collect exact evidence and fill owned source/test paths.
