# Use live board before Prasan delegation

Owner: codex
Conversation: 01a26ad1
Lease-until: 2026-12-12 23:36 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 22:51 +0700
Branch: codex/prasan-board-guard-1212
Last commit: -
Plan: -

## Goal
User: fix Prasan sending stale or incorrect work; use live board as source of truth.

## Doing now
Investigated dispatch; implementation remains pending. AI Watch stopped to avoid further stale resumes; claim can automatically restart it.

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
- AI Watch PR #474 merged; prior running watcher used older code. Stopped it using ai_watch.py stop; claim automatically restarted it and it was stopped again.
- Prasan core/orchestrator.py dispatches model-generated instructions directly; core/server.py only supplies a selected-checkout snapshot to a new coordinator session. Do not mistake prompt guidance for a verified dispatch guard.

## Done
- Read live board, fetched both repos, created isolated worktrees.

## Next
1. Design and implement a task-identity and live-board/lease guard at the Prasan worker-dispatch boundary; fail closed on uncertain board state without breaking non-MICE projects.
2. Verify, commit and submit Prasan PR; record evidence and MICE change log.

## Blocked
- No implementation yet. Preserve AI Watch OFF until the merged fix is running from a verified up-to-date checkout.
