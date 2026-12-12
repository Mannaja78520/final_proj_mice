# Gate Prasan worker dispatch on current board and lease

Owner: codex
Conversation: 01a26ad1
Lease-until: 2026-12-12 23:51 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 23:06 +0700
Branch: codex/prasan-lease-gate-1212
Last commit: -
Plan: -

## Goal
Prevent duplicate or stale Prasan dispatch; use the shared live board and lease before starting workers.

## Doing now
Investigate a safe shared-board dispatch contract. Implement and test fail-closed checks in isolated Prasan checkout.

## File status
Baseline: MICE edf377cf, Prasan 5f28c59.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-lease-gate-1212.md` | Task and user decisions | added | not run | uncommitted |
| `prasan:core/orchestrator.py` | Enforce live task lease at worker dispatch | pending | not run | uncommitted |
| `prasan:tests/test_app.py` | Verify stale and concurrent cases | pending | not run | uncommitted |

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
