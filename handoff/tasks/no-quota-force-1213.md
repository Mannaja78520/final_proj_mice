# Do not reassign live task on quota alone

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:no-quota-force
Conversation: 01a26d11
Lease-until: 2026-12-13 10:05 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 09:20 +0700
Branch: codex/no-quota-force-1213
Last commit: -
Plan: -

## Goal
Do not reassign an owned task merely because its AI quota is exhausted; no evidence proves the worker has stopped.

## Doing now
Update watcher reassignment and completion takeover to wait for an owner release; add focused regression tests. Leave cross-machine atomic claims and fencing to atomic-task-claim-1213.

## File status
Baseline: 3e84ba14. No code edits yet.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/no-quota-force-1213.md` | Scope and handoff | added | pending | this checkpoint |
| `tools/limitwatch/lease_dispatch.py` | Prevent quota-only owner takeover | pending | not run | uncommitted |
| `tools/limitwatch/completion.py` | Prevent queued quota-only takeover | pending | not run | uncommitted |
| `qc/checks/check_ai_watch_lease.py` | Reassignment regression checks | pending | not run | uncommitted |

## Facts found
- `lease_dispatch.py` treats a limit or low quota as proof that an old worker cannot write; this does not prove process termination.
- `completion.py:_take_when_free` also consumes that assertion before takeover.
- User asks safe handoff; pause when worker termination is unknown. Separate unresolved work: cross-machine atomic claim and fencing.

## Done
- Branched from origin/main; reviewed ai-watch subsystem rules.

## Next
1. Add fail-closed checks and regression tests, then run changed QC and deliver PR.

## Blocked
- Nothing.
