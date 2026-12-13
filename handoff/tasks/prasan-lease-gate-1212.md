# Gate Prasan worker dispatch on current board and lease

Owner: codex
Conversation: 01a26ad1
Lease-until: 2026-12-13 09:44 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 08:59 +0700
Branch: codex/prasan-lease-gate-1212
Last commit: 1fb2900b
Plan: -

## Goal
Prevent duplicate or stale Prasan dispatch; use the shared live board and lease before starting workers.

## Doing now
Investigate a safe shared-board dispatch contract. Implement and test fail-closed checks in isolated Prasan checkout.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: edf377cf

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |

## Facts found
- User decisions: pause new dispatch if board unreadable; only lease holder dispatches; do not duplicate if old process alive; create and lease task for new work; ordinary questions remain available.
- Watcher is stopped; claim can auto-start it using old code, so explicitly stop and verify after claim.
- Live board at 23:02 warned git fetch failed; branch information could be old. Subsequent fetch succeeded.
- Prasan running process uses old checkout; PR #13 merged to main but is not loaded by running process.

## Done
- Grilled user, read task board, created isolated worktrees from fetched origins.

## Next
1. Define cross-process task identity, atomic claim and live process ownership contract.
2. Implement with fail-closed handling and focused tests; verify without actual model calls.
3. Deliver PRs and only then deploy a verified runtime.

## Blocked
- Nothing.
