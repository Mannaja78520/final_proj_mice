# Choose Codex and Claude effort by execution phase

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude_agy
Queue-reason: waiting for provider capacity
Priority: urgent
Queue: auto
Tier: hard
Kind: project
Conversation: auto-20270102045232
Lease-until: 2027-01-02 05:37 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 04:52 +0700
Branch: claude/ai-watch-effort-by-phase
Last commit: -
Plan: A53-6

## Goal
Choose Codex and Claude effort by execution phase.

## Requirements and decisions
- User chat 2027-01-01, approved fix: Use medium for the initial Codex/native Claude implementation attempt (retain the configured model by difficulty), high for explicit planning and for evidence-triggered escalation. Retry with high after a real blocker or failed approach warrants it, preserve upgraded effort across handoff/wake, and honor explicit overrides, provider capability and safety. Keep approved Gemini behavior unchanged, and do not raise the backup Claude AGY pool by default.
- Hard because changes affect several managed task transitions. Keep unrelated tasks and providers scoped. Compare fixed fixtures, no paid worker trials solely for measurement.

## Plan
1. Fetch and reconcile the live lease and origin baseline. Trace the affected state machine and independent entry points, record concrete file ownership before editing, and get independent plan review.
2. Trace new, handoff, wake and continued launches through tier/role resolution, direct gates, configured model aliases and usage accounting. Compare identical fixtures for normal/hard/architect workers, explicit planners/advisors, escalation, quota recovery and retry without progress. Test actual argv, tracking, forecast compatibility and independent review. Check canonical rule conflict against the new explicit user policy and keep any authorized rule update narrowly scoped.
3. Prove the regression with scoped checks and mutation, update one changelog entry, run changed QC, open a draft with auto-merge and follow exact-head independent review and GitHub QC through verified merge.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/ai-watch-effort-by-phase.md | User requirements, plan and acceptance | recorded | live board | uncommitted |

## Next
1. Claim managed worktree, collect exact evidence and fill owned source/test paths.
