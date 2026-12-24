# Install, uninstall and Update button on a clean Windows

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: hard
Kind: project
Conversation: deploy-full
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 06:27 +0700
Branch: claude/deploy-full-1223
Last commit:
Plan:

## Goal
User 2026-12-23: run the leftover install test: install and uninstall on a clean Windows, then the Update button (items 1 and 2 of `leftover-verify-1223`).

## Requirements and decisions
- 2026-12-23 (project thread, user): spread the waiting computer work over the available AIs and really do it.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi: use your own hub copy on a free port with throwaway data, and stop only what you started.
- Friend repos (Face_Regonize, Photobooth, APOE, All-Jao-Games) are read-only.
- The test PC is VirtualBox only (`tools/deploy_qc.py`), never this PC's own installation.
- Accepted when: `run --level full` passes install, check, reboot, check, repeat, check, uninstall and leftovers; the packaged MiceHub.exe updates itself and a partner app from throwaway repos without losing data; numbers are in `docs/experiments/experiment-records.md`. Two earlier test PCs (mice-deploy-1205-*) are kept until the user agrees to delete them.

## Doing now
Plan: `main_python/hub_update.py`, `main_python/hub_api_support.py` and `qc/checks/check_self_update.py` for the Update button. Also run the full level from origin/main, read the log of the first step that fails, fix the cause in the installer on this branch, run again. The same failure twice means a different approach. Then the Update test.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 274dc12e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- The first full run (23 Dec) was cut during a very slow download (150 to 600 kB/s). Two faults it showed are already fixed on main: a failed install reported as good (`Get-InstallProblem`), and the second install asking for the whole 26 GB again (`need_gb`).
- The graphics-card packages installed on a PC without such a card come from the friend repo Face_Regonize, which is read-only here: tell the user, do not edit.
- The published `app` branch holds a program from 2026-08-19 (9.7 MB). A fresh build is 44.9 MB, and Update offered to replace it with the old one. Fixed here. Publishing a new one is public, so the user decides.

## Done
- 2026-12-23 22:25: full run started in the background (computer time only, no AI needed until it ends).
- 2026-12-24 06:27: Update never goes back to an older program; check_self_update 35 passed, check_app_handout 19 passed.
- 2026-12-24 06:39: Update button test with the real packaged program 13/13 (numbers in the experiment records). `MICEHub.spec` stops only the program in its own output folder.
- 2026-12-24 06:39: second full VM run started.

## Next
1. Second full run: `python tools/deploy_qc.py run --level full --wait`, log in `.local/deploy_run2.log`.
2. Read its result, fix what fails, record the numbers.
3. Ask the user once whether to publish a new `app` branch.

## Blocked
- nothing

