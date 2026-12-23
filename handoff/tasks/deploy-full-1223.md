# Install, uninstall and Update button on a clean Windows

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation: deploy-full
Lease-until: 2026-12-23 23:08 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 22:23 +0700
Branch: claude/deploy-full-1223
Last commit: -
Plan: -

## Goal
User 2026-12-23: run the leftover install test: install and uninstall on a clean Windows, then the Update button (items 1 and 2 of `leftover-verify-1223`).

## Requirements and decisions
- 2026-12-23 (project thread, user): spread the waiting computer work over the available AIs and really do it.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi: use your own hub copy on a free port with throwaway data, and stop only what you started.
- Friend repos (Face_Regonize, Photobooth, APOE, All-Jao-Games) are read-only.
- The test PC is VirtualBox only (`tools/deploy_qc.py`), never this PC's own installation.
- Accepted when: `run --level full` passes install, check, reboot, check, repeat, check, uninstall and leftovers; the packaged MiceHub.exe updates itself and a partner app from throwaway repos without losing data; numbers are in `docs/experiments/experiment-records.md`. Two earlier test PCs (mice-deploy-1205-*) are kept until the user agrees to delete them.

## Doing now
Plan: run the full level from origin/main, read the log of the first step that fails, fix the cause in the installer on this branch, run again. The same failure twice means a different approach. Then the Update test.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 274dc12e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- none yet

## Done
- 2026-12-23 22:25: full run started in the background (computer time only, no AI needed until it ends).

## Next
1. `python tools/deploy_qc.py run --level full --now`, log in `_out/deploy_full_1223.log`.
2. Update button test with throwaway repos.

## Blocked
- nothing

