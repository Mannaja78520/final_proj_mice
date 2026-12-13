# Cloud work selection and live PR tracking

Owner: codex:cloud-board-1213
Conversation: current
Lease-until: 2026-12-13 15:42 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 15:06 +0700
Branch: codex/cloud-board-1213
Last commit: 1f5308c6
Plan: -

## Goal
Select Cloud-suitable work, track exact GitHub PRs across repos, and prepare Cloud handoffs. Keep independent AI review and token measurement as separate work.

## Doing now
Checkpoint the first implementation of explicit repo/PR tracking, then implement work selection and prepare user-facing instructions. This is incomplete; do not mark ready or auto-merge.

## File status
Baseline: ede9b955

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/cloud_board.json` | Explicit five user-designated PRs | uncommitted | live read-only query 5/5 | uncommitted |
| `tools/handoff_live.py` | Exact PR lookup and fail-closed display | uncommitted | changed QC 286/0 | uncommitted |
| `qc/checks/check_handoff_live.py` | Cross-repo, CI and missing-data cases | uncommitted | changed QC 286/0 | uncommitted |
| `docs/systems.json` | Assign config to agents | uncommitted | changed QC 286/0 | uncommitted |
| `docs/systems/agents.md` | Generated system index | uncommitted | changed QC 286/0 | uncommitted |
| `docs/CHANGELOG.md` | Generated change log | uncommitted | changed QC 286/0 | uncommitted |
| `docs/changelog/entries/2026-12-13-cloud-pr-tracking.md` | Change log entry | uncommitted | changed QC 286/0 | uncommitted |
| `docs/experiments/experiment-records.md` | QC and live lookup evidence | uncommitted | changed QC 286/0 | uncommitted |
| `handoff/tasks/cloud-board-1213.md` | Current status and next step | uncommitted | not run after this edit | uncommitted |

## Decisions
- User 2026-12-13: the user will send MICE PRs 479, 463, 443 and Photobooth PRs 1 and 2 to Claude; do not duplicate dispatch.
- GitHub PR state does not prove the Cloud session started; never infer execution from PR alone.

## Facts found
- Board originally reads merged history for secondary repos with a limit of one, so exact PR query is required.
- `cloud_github` now queries repository plus PR number and fails closed on GraphQL errors; `cloud_rows` distinguishes merged, closed, open CI and unknown.
- Read-only live lookup returned 5/5 known PRs on 2026-12-13. Changed QC 286 passed, 0 failed, 78.1 s.
- QC and systems build touched generated assets and system headers; compare staged/unstaged changes before committing, do not include unrelated outputs blindly.
- PR #485 is draft. User wants selection and tracking, not merely tracking. No automatic candidate selection or multi-AI review has been implemented.

## Done
- Created worktree from fetched main, implemented and tested first tracking slice.

## Next
1. Complete exe rebuild because config changed; record result.
2. Add conservative Cloud candidate selection with explicit blocked/unknown handling, avoid duplicate assigned work and expose actionable briefs.
3. Complete 4-language Help and verification, update experiment evidence, run changed QC and sabotage, then ready PR and label auto-merge.
4. Resume independent reviewer and token measurement task on PR #482 separately.

## Blocked
- None. Draft remains incomplete.
