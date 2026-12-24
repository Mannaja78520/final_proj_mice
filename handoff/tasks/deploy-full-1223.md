# Install, uninstall and Update button on a clean Windows

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: hard
Kind: project
Conversation: deploy-full
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 19:55 +0700
Branch: claude/install-github-1224
Last commit: f796d537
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
6. After review round 1: `tools/installer/system.py` cleans the environment in its two direct starts too (tested in `qc/checks/check_installer.py`); `on_github.py` starts its phases the same way and never repeats an equal step; the workflow tests the labelled commit and takes only its two exact labels.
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

## Plan review
- Round 1, gemini: CHANGES
  - Wrong assumption in `deploy-full-1223.md` ("`system.py` drops `PSModulePath` for every program it starts"): `Net._warm_win_tls` (`system.py`), `Hardware._powershell` (`system.py`), and `_read_windows_devices` (`resource_hardware.py`) call Windows PowerShell without `child_env()`, and `check_installer.py` only tests `Runner`; pass `env=child_env()` there or strip `PSModulePath` once at startup.
  - Missed caller in `on_github.py`: `install-test.yml` runs Python under GitHub's default `pwsh` shell, so `guest.ps1`, `install.ps1`, and `uninstall.ps1` still run in Windows PowerShell 5.1 with PowerShell 7's `PSModulePath` unless stripped or run with `shell: cmd`.
  - Commit mismatch in `install-test.yml`: on `pull_request` `labeled`, `actions/checkout@v4` checks out the PR merge commit while `on_github.py` fetches `install.ps1`/`uninstall.ps1` from `INSTALL_SHA` and `install.ps1` clones `INSTALL_REF`; pin `ref: ${{ github.event.pull_request.head.sha || github.sha }}` (and match exact label names instead of `startsWith`, which silently runs `quick` on a typo like `install-test-ful`).
  - Redundant step in `on_github.py`: removing `"reboot"` from `full` leaves two back-to-back `"check"` steps with nothing between them (seen in `experiment-records.md`); collapse consecutive duplicate `check` steps and assert the step list in `check_deploy_qc.py`.
  - Item 1 of `leftover-verify-1223.md` is not satisfied by GitHub's runner: it skips `reboot` (required in `deploy-full-1223.md`) and has Git/Python/VC++ preinstalled, so `Remove-Tools` and `Remove-DeadPythonRules` (`vm-winget-uninstall-1205`) never run; do not close item 1 without keeping those uncovered checks open.
  - Item 2 of `leftover-verify-1223.md` and acceptance in `deploy-full-1223.md` require live partner-app update while apps run, minimal Python env, and cold font, but `experiment-records.md` only tested `MiceHub.exe` self-update (13/13); test those or keep them open when updating `leftover-verify-1223`.
- Answers to round 1 (2026-12-24 19:55):
  - Environment: right. Fixed for `_warm_win_tls` and `Hardware._powershell`, with a test. `main_python/resource_hardware.py` stays: that is the hub, and the installer already starts the hub with a clean environment.
  - Workflow start, commit and labels: right. Fixed, and `check_deploy_qc` guards them.
  - Two equal checks in a row: right. `steps_here` drops the second.
  - Items 1 and 2 of `leftover-verify-1223`: right. They stay open and now say only what is really left.

Plan decision: claude - accept all six points; GitHub proves the normal install, and what it cannot prove stays open in leftover-verify-1223
