# Preserve the measured Face NPU and GPU results

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Tier: simple
Kind: project
Conversation: 01a2c03c-d804-7ab0-91f3-4e4c98b4cded
Lease-until: 2026-12-29 14:10 +0700
Status: doing
Waiting-for:
Updated: 2026-12-29 12:40 +0700
Branch: claude/face-npu-record-1224
Last commit: -
Plan: face-npu-record-1224

## Goal
Land the existing Face NPU benchmark records in PR #672.

## Requirements and decisions
- 2026-12-29, user chat: clear pending board work while preserving local edits. The existing PR supplies both measured runs. Preserve those entries and all newer main records exactly.

## Doing now
Merge current main into the existing PR branch. Reconcile the append-only benchmark sections, regenerate the changelog, and verify both sections are retained byte for byte. Run changed QC and track both GitHub checks and merge.

## File status
Baseline: 7ed78127

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/experiments/experiment-records.md` | Preserve both NPU benchmark sections and upstream entries | pending | not run | uncommitted |
| `docs/changelog/entries/2026-12-24-face-npu-load-record.md` | Existing PR entry | pending | not run | uncommitted |
| `docs/CHANGELOG.md` | Regenerate from both branches | pending | not run | uncommitted |
| `handoff/tasks/face-npu-record-1224.md` | Record scope and release evidence | doing | board lease | this checkpoint |

## Next
Resolve the two docs conflicts and verify the changed scope.

## Blocked
GitHub quick QC failed on an older PR body lacking the Not run line. The current body already includes that line. Both GitHub gates must rerun on the reconciled head.
