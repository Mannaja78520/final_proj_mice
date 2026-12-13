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
Analyze shared authority lifecycle, legacy watcher callers, cross-machine worker fencing and safe migration before changing guards.

## File status
Baseline: 4e1a9a72. No code edits yet.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/atomic-task-claim-1213.md` | Task and findings | added | pending | this checkpoint |
| `docs/experiments/experiment-records.md` | Git local race baseline | modified | changed QC 72/0 before raw link | uncommitted |
| `docs/experiments/2026-12-13_atomic_claim/race-output.txt` | Raw race output | added | pending | uncommitted |
| `docs/systems/rl-compare.md` | Generated system inventory | modified | pending | uncommitted |
| `docs/changelog/entries/2026-12-13-atomic-claim-race-baseline.md` | Race baseline changelog | added | pending | uncommitted |
| `docs/CHANGELOG.md` | Generated changelog | modified | pending | uncommitted |

## Facts found
- Existing claim lock is inside each worktree. A local common-dir lock cannot protect separate machines.
- Two claim implementations must participate: `tools/handoff.py:255` and `tools/limitwatch/lease_dispatch.py:252`; fixing only the CLI leaves watcher claims unprotected.
- 2026-12-13 local isolated Git bare repo experiment: 3 simultaneous-create races, exactly one success each; raw exit codes [1,0], [0,1], [0,1], recorded in experiment-records. This does not prove GitHub behavior, old-worker fencing or recovery.
- A fast-forward-only remote claim ref can arbitrate contenders, but task owner/lease metadata and remote authority must be updated and released consistently; lost responses, process crashes, stale workers and old clients must fail closed. Expiry alone does not prove the old worker stopped. No protected rule or guard may be weakened.
- Requirements: user requested cross-worktree and cross-machine exclusion; retain existing safety guards, fail closed when authority cannot be checked. Cost: remote network and concurrent tests; risk: stale or stranded worker. Better approach requires shared atomic authority and explicit fencing.

## Done
- Created isolated branch from origin/main.

## Next
1. Design remote authority lifecycle, lost-response recovery, old-client migration and worker fencing across both callers; prove safety before implementation.
2. Implement, test competing claims and inaccessible authority, run changed QC and deliver PR.

## Blocked
- Nothing.
