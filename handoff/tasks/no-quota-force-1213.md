# Do not reassign live task on quota alone

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: 01a26d11
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-13 09:29 +0700
Branch: codex/no-quota-force-1213
Last commit: -
Plan: -

## Goal
Do not reassign an owned task merely because its AI quota is exhausted; no evidence proves the worker has stopped.

## Doing now
Prepare PR after changed QC; keep cross-machine atomic claims and fencing in atomic-task-claim-1213.

## File status
Baseline: 3e84ba14. No code edits yet.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/no-quota-force-1213.md` | Scope and handoff | added | pending | this checkpoint |
| `tools/limitwatch/lease_dispatch.py` | Prevent quota-only owner takeover | modified | QC 597/0 | this checkpoint |
| `tools/limitwatch/completion.py` | Prevent queued quota-only takeover | modified | QC 597/0 | this checkpoint |
| `qc/checks/check_ai_watch_lease.py` | Reassignment regression checks | modified | QC 597/0 | this checkpoint |
| `qc/checks/check_ai_failover.py` | Expired-owner regression and proven-stop simulation | modified | QC 597/0 | this checkpoint |
| `qc/checks/check_ai_completion.py` | Queued takeover regression | modified | QC 597/0 | this checkpoint |
| `qc/checks/check_auto_dispatch.py` | Keep unowned work runnable while expired owner waits | modified | QC 597/0 | this checkpoint |
| `docs/changelog/entries/2026-12-13-quota-takeover-waits.md` | Changelog entry | added | QC 597/0 | this checkpoint |
| `docs/CHANGELOG.md` | Generated changelog | modified | QC 597/0 | this checkpoint |
| `docs/experiments/experiment-records.md` | QC results and setup | modified | QC 597/0 | this checkpoint |
| `docs/experiments/2026-12-13_quota_takeover/qc-results.txt` | Raw QC results | added | QC 597/0 | this checkpoint |
| `docs/systems/rl-compare.md` | Generated file inventory | modified | QC 597/0 | this checkpoint |

## Facts found
- `lease_dispatch.py` treats a limit or low quota as proof that an old worker cannot write; this does not prove process termination.
- `completion.py:_take_when_free` also consumes that assertion before takeover.
- User asks safe handoff; pause when worker termination is unknown. Separate unresolved work: cross-machine atomic claim and fencing.
- First changed QC: 578 passed, 8 failed, 115.3s: legacy tests assumed expiry or quota proves termination; after regression changes, changed QC 597 passed, 0 failed, 79.9s. Tests exercise takeover under simulated trusted stop evidence. No live dispatch.

## Done
- Branched from origin/main; reviewed ai-watch subsystem rules.
- Implemented fail-closed watcher and queued takeover; changed QC passed 597/0 twice (79.9s, 97.5s).

## Next
1. Push changes and open PR with auto-merge; GitHub runs full QC.

## Blocked
- Cross-machine atomic claims and fencing remain open in atomic-task-claim-1213; no trusted stop-proof source is implemented, so owned tasks wait for explicit release.
