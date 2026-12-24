# Install, uninstall and Update button on a clean Windows

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: hard
Kind: project
Conversation: deploy-full
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 16:13 +0700
Branch: claude/install-github-1224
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
Plan (2026-12-24): four VirtualBox runs gave no complete result because the test PC freezes. Run the same steps on a throw-away Windows of GitHub.
1. `tools/deploy_vm/on_github.py` runs the phases of `tools/deploy_vm/guest.ps1` there; it refuses any PC that is not GitHub's own.
2. `.github/workflows/install-test.yml` starts it by hand or by a label only, never by a push (user 2026-12-03: only when asked).
3. `qc/checks/check_deploy_qc.py` guards both rules.
4. Run quick, then full; fix the installer where a step fails; write the numbers in `docs/experiments/experiment-records.md`.
5. Faults of the first full run: `config/install.json` and `tools/installer/steps.py` accept Node 24 only; `tools/installer/system.py` drops `PSModulePath` for every program it starts; `config/deploy_qc.json` ignores the folders of a Firefox that was there before; the workflow removes the Android tools of GitHub's PC to make room. Guarded in `qc/checks/check_installer.py` and `qc/checks/check_deploy_qc.py`.
Risk: a broken test could remove MICE from a real PC, so the refusal is checked. Not proven there: Windows without Git and Python, a restart, private friend repos.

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

- 2026-12-24 15:46: VM runs 2, 3 and 4 gave no complete result (cut by a shutdown, froze, no desktop). See the experiment records.
- 2026-12-24 17:19: full install test passed on GitHub's Windows (run 51559477120, 23.9 minutes of steps). Restart, real graphics card, virtual camera and All-Jao Games are not covered there.

## Next
1. Second AI reviews the plan and the diff, then merge PR 673.
2. Update `leftover-verify-1223` items 1 and 2.
3. Ask the user once whether to publish a new `app` branch.

## Blocked
- nothing

