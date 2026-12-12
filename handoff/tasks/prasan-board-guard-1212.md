# Use live board before Prasan delegation

Owner: codex
Conversation: 01a26ad1
Lease-until: 2026-12-12 23:26 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 22:41 +0700
Branch: codex/prasan-board-guard-1212
Last commit: -
Plan: -

## Goal
User: fix Prasan sending stale or incorrect work; use live board as source of truth.

## Doing now
Inspect Prasan coordinator dispatch and implement a fail-closed live board check for projects that expose the MICE handoff board.

## File status
Baseline: 9a018d96; Prasan cbfab01.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-board-guard-1212.md` | Track Prasan board guard | added | not run | uncommitted |
| `prasan:core/server.py` | Provide board truth to coordinator/dispatch | pending | not run | uncommitted |
| `prasan:core/orchestrator.py` | Guard worker dispatch | pending | not run | uncommitted |
| `prasan:tests/test_app.py` | Regression tests | pending | not run | uncommitted |

## Facts found
- Prasan core/tasks.py project_context is a checkout-local snapshot, omits waiting_for and explicitly excludes other worktrees and PRs.
- Running Prasan checkout predates current origin/main; do not overwrite its dirty main checkout.
- AI Watch PR #474 merged; running watcher still uses older code.

## Done
- Read live board, fetched both repos, created isolated worktrees.

## Next
1. Inspect handoff board/check contracts and guard dispatch without blocking ordinary projects.
2. Verify, commit and submit Prasan PR; record evidence and MICE change log.

## Blocked
- Nothing.
