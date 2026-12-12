# Refuse stale or ambiguous task lease decisions

Owner: codex
Conversation: 01a26ad1
Lease-until: 2026-12-13 00:04 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 23:19 +0700
Branch: codex/handoff-fail-closed-1212
Last commit: -
Plan: -

## Goal
User confirmed: if the live board cannot be trusted, pause new task dispatch and explain why.

## Doing now
Implemented fail-closed task truth and blocked/waiting verdict; preparing checked commit and PR.

## File status
Baseline: edf377cf.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/handoff-fail-closed-1212.md` | Record scope and decision | added | not run | uncommitted |
| `tools/handoff_live.py` | Refuse untrusted truth | modified | changed QC 787/0 | uncommitted |
| `tools/handoff.py` | Report uncertainty without traceback | modified | changed QC 787/0 | uncommitted |
| `tools/handoff_lease.py` | Block waiting/blocked claims | modified | changed QC 787/0 | uncommitted |
| `qc/checks/check_handoff_live.py` | Failed fetch and conflicting copy checks | modified | changed QC 787/0 | uncommitted |
| `qc/checks/check_handoff_lease.py` | Blocked/waiting checks and isolated fixture | modified | changed QC 787/0 | uncommitted |
| `qc/checks/check_handoff_fields.py` | Isolated no-remote fixture | modified | changed QC 787/0 | uncommitted |
| `docs/changelog/entries/2026-12-12-handoff-uncertain-board.md` | Changelog | added | changed QC 787/0 | uncommitted |
| `docs/CHANGELOG.md` | Built changelog | modified | changed QC 787/0 | uncommitted |
| `docs/experiments/experiment-records.md` | QC evidence | modified | pending QC | uncommitted |

## Facts found
- handoff_live.truth invokes fetch but discards errors, then selects newest rather than resolve_copy; check/claim can act on stale or ambiguous information.
- Board at 23:02 had an actual fetch error; branch data could be old. A subsequent fetch succeeded.
- AI Watch is intentionally stopped; claim can automatically restart it using old code. Stop it again if necessary.

## Done
- Confirmed user wants fail-closed behavior; read agents system header.
- Changed QC 787 passed, 0 failed in 71.1s with fake task copies and offline fetch; no live dispatch attempted.

## Next
1. Add focused regression, fix unsafe task truth; run changed QC.
2. Push, open PR, then integrate the trustworthy check into Prasan worker dispatch.

## Blocked
- Nothing.
