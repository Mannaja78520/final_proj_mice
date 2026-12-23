# Close finished task files and fix two QC snags found in the AI Watch trial

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation:
Lease-until: 2026-12-23 21:09 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 20:28 +0700
Branch: claude/close-done-tasks-1223
Last commit: fcf37410
Plan: -

## Goal
Finish the approved 10-item plan: close task files whose work is merged, and fix the two QC snags the AI Watch trial (PR 617) showed.

## Requirements and decisions
- 2026-12-23, project thread, user: "โอเคงั้นแก้เลยๆ เอาทั้งหมดให้เสร็จเลย" approves all 10 items; item 4 is closing finished task files.
- Old idle task files with real work left (hardware, songs, repo split) stay open.

## Doing now
Closing files with `handoff.py tidy --close`, then `--changed` QC and the PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ec356aca

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/archive/tasks_done.md` | - | modified | not run | fcf37410 |
| `docs/changelog/entries/2026-12-23-qc-unknown-name.md` | - | added | not run | uncommitted |
| `handoff/tasks/ai-owner-proof-1223.md` | - | deleted | not run | 4b02846f |
| `handoff/tasks/auto-review-1223.md` | - | deleted | not run | 4b02846f |
| `handoff/tasks/help-per-app-1123.md` | - | deleted | not run | 4b02846f |
| `handoff/tasks/help-translate-1124.md` | - | deleted | not run | 4b02846f |
| `handoff/tasks/mice-rebrand-1123.md` | - | deleted | not run | 4b02846f |
| `handoff/tasks/ponytail-trial-1209.md` | - | deleted | not run | 4b02846f |
| `handoff/tasks/rule-clarity-1223.md` | - | deleted | not run | fcf37410 |
| `handoff/tasks/shared-memory-1120.md` | - | deleted | not run | 4b02846f |
| `handoff/tasks/shared-memory-1223.md` | - | deleted | not run | 4b02846f |
| `handoff/tasks/stop-check-load-1223.md` | - | deleted | not run | fcf37410 |
| `handoff/tasks/web-skills-1223.md` | - | deleted | not run | 4b02846f |
| `qc/checks/check_drive_root_guard.py` | - | modified | not run | a630efa4 |
| `qc/checks/check_hard_timeout.py` | - | modified | not run | uncommitted |
| `qc/checks/check_qc_quiet.py` | - | modified | not run | a630efa4 |
| `qc/run_qc.py` | - | modified | not run | a630efa4 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `qc/run_qc.py` `_unknown`: refuses before the run lock, because a child run would wait for the lock its parent holds.

## Done
- Unknown check name exits 2; red when the refusal is switched off. Drive guard 12/12 with TEMP inside the worktree.

## Next
1. Follow the PR to merge, then `python tools/handoff.py tidy --close close-done-tasks-1223`.

## Blocked
- nothing
