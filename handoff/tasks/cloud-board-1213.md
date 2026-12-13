# Cloud work selection and live PR tracking

Owner: codex:cloud-board-1213
Conversation: current
Lease-until: 2026-12-13 15:35 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 14:50 +0700
Branch: codex/cloud-board-1213
Last commit: -
Plan: -

## Goal
User asks the board to identify cloud-suitable work and track explicitly linked GitHub PRs and current CI without incorrectly claiming completion. Prepare work briefs; user sends to Claude Duet.

## Doing now
Inspect agents system header, live board data and tests; design narrow, conservative matching and selection. Separate cross-provider review and token measurement under review-routing-1213.

## File status
Baseline: ede9b955

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/cloud-board-1213.md` | Track task and decisions | uncommitted | not run | uncommitted |

## Facts found
- User reserved MICE PRs 479, 463, 443 and Photobooth PRs 1 and 2 for Claude; do not duplicate dispatch.
- `tools/handoff_live.py` fetches live GitHub PR and check metadata; task matching currently uses branch and primary repo.
- Duet is manual handoff; GitHub visibility cannot prove a cloud session started without explicit association.

## Done
- Read live board and relevant rules; created worktree from fetched origin/main.

## Next
1. Inspect existing board implementation, task fields, and tests; choose explicit PR identity and fail-closed selection.
2. Implement and validate, record change log, push PR with auto-merge only after checks.
3. Prepare additional safe Cloud-ready jobs without duplicating reserved PRs.

## Blocked
- None.
