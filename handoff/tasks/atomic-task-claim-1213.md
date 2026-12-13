# Atomic task claim across machines

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:atomic-claim
Conversation: 01a26d11
Lease-until: 2026-12-13 09:56 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 09:11 +0700
Branch: codex/atomic-task-claim-1213
Last commit: -
Plan: -

## Goal
Make task claims atomic across worktrees and machines; fail closed on uncertain authority. User wants Prasan dispatch to avoid duplicate workers.

## Doing now
Inspect handoff claims, their callers, Git remote atomic capabilities and race tests; choose a safe backward-compatible protocol.

## File status
Baseline: 4e1a9a72. No code edits yet.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/atomic-task-claim-1213.md` | Task and findings | added | pending | this checkpoint |

## Facts found
- Existing claim lock is inside each worktree. A local common-dir lock cannot protect separate machines.
- Requirements: user requested cross-worktree and cross-machine exclusion; retain existing safety guards, fail closed when authority cannot be checked. Cost: remote network and concurrent tests; risk: stale or stranded worker. Better approach requires shared atomic authority and explicit fencing.

## Done
- Created isolated branch from origin/main.

## Next
1. Inspect current claim and all callers, then document protocol and test budget.
2. Implement, test competing claims and inaccessible authority, run changed QC and deliver PR.

## Blocked
- Nothing.
