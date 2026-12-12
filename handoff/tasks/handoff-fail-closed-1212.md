# Refuse stale or ambiguous task lease decisions

Owner: codex
Conversation: 01a26ad1
Lease-until: 2026-12-12 23:53 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 23:08 +0700
Branch: codex/handoff-fail-closed-1212
Last commit: -
Plan: -

## Goal
User confirmed: if the live board cannot be trusted, pause new task dispatch and explain why.

## Doing now
Reproduce unsafe task truth on fetch failure and ambiguous copies, then make handoff check and claim fail closed with regression coverage.

## File status
Baseline: edf377cf.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/handoff-fail-closed-1212.md` | Record scope and decision | added | not run | uncommitted |
| `tools/handoff_live.py` | Refuse untrusted truth | pending | not run | uncommitted |
| `tools/handoff.py` | Report uncertainty without traceback | pending | not run | uncommitted |

## Facts found
- handoff_live.truth invokes fetch but discards errors, then selects newest rather than resolve_copy; check/claim can act on stale or ambiguous information.
- Board at 23:02 had an actual fetch error; branch data could be old. A subsequent fetch succeeded.
- AI Watch is intentionally stopped; claim can automatically restart it using old code. Stop it again if necessary.

## Done
- Confirmed user wants fail-closed behavior; read agents system header.

## Next
1. Add focused regression, fix unsafe task truth; run changed QC.
2. Push, open PR, then integrate the trustworthy check into Prasan worker dispatch.

## Blocked
- Nothing.
