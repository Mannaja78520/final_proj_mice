# Gate Prasan worker dispatch on current board and lease

Owner:
Tier: normal
Queue-reason: Changed QC check_changelog failed twice; inspect untracked entry and preserve local changes before retry.
Queue: manual
Conversation: 01a26d11
Lease-until:
Status: blocked
Waiting-for: atomic shared-claim dependency and stable task/process identity contract
Updated: 2026-12-13 09:08 +0700
Branch: codex/prasan-lease-gate-1212
Last commit: 1fb2900b
Plan: -

## Goal
Prevent duplicate or stale Prasan dispatch; use the shared live board and lease before starting workers.

## Doing now
Investigate task identity, atomic claim and live-process checks before wiring worker dispatch; preserve existing watcher state.

## File status
Baseline: edf377cf. Unrelated pre-existing changes to apps, web, PLAN and plan_state are not owned.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-lease-gate-1212.md` | Task, contract and findings | modified | changed QC 72/0 (before release metadata) | this checkpoint |
| `docs/changelog/entries/2026-12-13-prasan-board-dispatch-check.md` | Record baseline checks | added | changed QC 72/0 | 655d3795 |
| `docs/CHANGELOG.md` | Generated changelog | modified | changed QC 72/0 | 655d3795 |
| `docs/experiments/experiment-records.md` | Baseline test record | modified | changed QC 72/0 | 655d3795 |
| `prasan:core/orchestrator.py` | Gate worker dispatch | pending | not run | uncommitted |
| `prasan:tests/test_app.py` | Gate and retry tests | pending | not run | uncommitted |

## Facts found
- User decisions: pause new dispatch if board unreadable; only lease holder dispatches; do not duplicate if old process alive; create and lease task for new work; ordinary questions remain available.
- Watcher is stopped; claim can auto-start it using old code, so explicitly stop and verify after claim.
- Live board at 23:02 warned git fetch failed; branch information could be old. Subsequent fetch succeeded.
- Prasan running process uses old checkout; PR #13 merged to main but is not loaded by running process.
- 2026-12-13: Prasan `codex/board-dispatch-1212` merged current origin/main at d84f67c and pushed. Unit suite: 65 passed, 0 failed, 35.033s; no provider calls. MICE changed QC: 72 passed, 0 failed, 26.9s.
- `core/orchestrator.py:240-261`: delegate IDs only have uniqueness within one plan; do not infer cross-plan task identity from an AI-produced ID. Stable task identity must be explicitly associated with the shared task.
- `core/orchestrator.py:72-76` marks running work stopped/skipped on startup without confirming that its subprocess exited. `core/chat.py:81-89` only holds the worker Popen in memory. A restart can therefore leave an old worker alive: persist process identity including host and creation time, check it conservatively, and pause when identity/liveness cannot be verified. Local model API calls need separate cancellation/completion proof rather than a PID.
- `tools/handoff.py:249-281` obtains board truth before a per-worktree lock; two worktrees can race even on one PC. A common Git directory lock alone is only same-machine coordination and a post-lock refresh is required; cross-machine correctness needs a shared atomic authority with fencing or fail closed. Parent is arranging a separate dependency task.
- Dispatch contract: obtain stable shared task identity and verify current board; atomic owner claim with unique fencing token; refuse blocked/done/ambiguous/unknown state and existing live or unverifiable worker; renew throughout execution and stop safely on lost authority; release only after actual termination; retry/failover must reacquire authorization. Normal read-only questions stay available. New work must first create a shared task safely; no inferred identity or destructive recovery.
- QC recovery: stage the new changelog entry so check_changelog can see it; changed QC 72 passed, 0 failed, 15.7 s. Prasan baseline 65/0 was before implementing a gate.

## Done
- Grilled user, read task board, created isolated worktrees from fetched origins.

## Next
1. Wait for atomic shared-claim dependency and agree on its API; define durable stable task identity and orphan-worker recovery before integrating.
2. Implement with fail-closed handling and focused tests; verify without actual model calls.
3. Deliver PRs and only then deploy a verified runtime.

## Blocked
- Safe dispatch depends on an atomic shared claim/fencing mechanism across worktrees and machines. No Prasan dispatch code has been changed; avoid claiming full protection until the dependency and orphan-worker handling are proven.
