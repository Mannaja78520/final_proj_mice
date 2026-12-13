# Gate Prasan worker dispatch on current board and lease

Owner: codex:prasan-lease
Tier: normal
Queue-reason: Changed QC check_changelog failed twice; inspect untracked entry and preserve local changes before retry.
Queue: auto
Conversation: 01a26d11
Lease-until: 2026-12-13 09:51 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 09:06 +0700
Branch: codex/prasan-lease-gate-1212
Last commit: 1fb2900b
Plan: -

## Goal
Prevent duplicate or stale Prasan dispatch; use the shared live board and lease before starting workers.

## Doing now
Investigate task identity, atomic claim and live-process checks before wiring worker dispatch; preserve existing watcher state.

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
- 2026-12-13: Prasan `codex/board-dispatch-1212` merged current origin/main at d84f67c and pushed. Unit suite: 65 passed, 0 failed, 35.033s; no provider calls. MICE changed QC: 72 passed, 0 failed, 26.9s.
- Prasan delegate IDs are generated within a plan; shared task identity and proof that the prior worker is no longer running must be established before safe dispatch. MICE claim locking is rooted in a checkout; assess cross-worktree races before relying on it.

## Done
- Grilled user, read task board, created isolated worktrees from fetched origins.

## Next
1. Resolve repeated check_changelog failure; then define cross-process task identity, atomic claim and live process ownership contract.
2. Implement with fail-closed handling and focused tests; verify without actual model calls.
3. Deliver PRs and only then deploy a verified runtime.

## Blocked
- Changed QC failed twice in check_changelog (71 passed, 1 failed, 18.4s and 17.4s): added changelog entry exists but was untracked during checks. Stop and investigate staging/check behavior before retry; do not push while red. Prasan code not modified.
