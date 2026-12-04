# On-demand VM deploy test and one-command full uninstall

Owner: gemini:deploy-qc
Conversation: mice-deploy-qc
Lease-until: 2026-12-04 02:52 +0700
Status: doing
Updated: 2026-12-04 02:07 +0700
Branch: claude/project-thread-8kdu4v
Last commit: see git log of the branch
Plan: -

## Goal
User 2026-12-03 (Thai): a QC that simulates the install in a VM, ONLY when asked (never in normal run_qc.py), with a choice of how to
test; and one command that removes everything by itself ("dynamic"), so leftovers never cause long QC hunts.
User 2026-12-03 20:56: Claude uses too many tokens, Gemini finishes this. PR #341 (draft).

## Doing now
Round 2 quick VM run (`20261203-222122_quick_auto`): `install` ok (31.4m), `check` ok (3.1m), `uninstall` hung at `- Git` because `Restore-Power` ran before `Remove-Tools` and put the idle VM to S3 sleep (11:09 PM dimmed screen). Fixed `uninstall.ps1` (`Restore-Power` after `Remove-Tools`, silent Inno/Burn/winget flags, `Start-Process`) + `guest.ps1` (`SetThreadExecutionState` keep-awake + compact manifest read) + QC checks (198/198, all sabotages caught). Pushing and starting Round 3 quick VM run.

## File status
Baseline: 78d251ec, main merged up to a3527467.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `install.ps1`, `tools/installer/*.py`, `tools/install_mice.py`, `config/install.json` | the installer writes down what it makes; caches inside our folder; Uninstall MICE.bat; PC stays awake; first window comes back | done | check_installer; installed once on a clean Windows in the VM (before main was merged) | 910cf3ea |
| `uninstall.ps1` | list + live search, backup, refusals, looks again; moved `Restore-Power` after `Remove-Tools`; silent Inno/Burn/winget flags + `Start-Process` | done | check_uninstall green (198/198) + sabotage 2/2 caught; Round 3 quick VM run starting | wip |
| `tools/deploy_qc.py`, `tools/deploy_vm/*`, `config/deploy_qc.json` | the on-demand VM test; non-blocking `sc.exe` + `SetThreadExecutionState` keep-awake + compact manifest read | done | check_deploy_qc green (198/198) + sabotage caught; Round 3 quick VM run starting | wip |
| `qc/checks/check_uninstall.py`, `qc/checks/check_deploy_qc.py` | new + guards for `Stop-Service`, `Restore-Power` order, silent `Remove-Tools`, VM keep-awake | done | scoped QC green (198/198) + all sabotages caught | wip |
| docs, README, Help (4 languages), changelog, layout, systems | | done | scoped QC | 910cf3ea |
| `docs/experiments/experiment-records.md` | numbers of the VM runs | pending | not run | uncommitted |

## Facts found
- Design and commands: `docs/deploy_test.md`. Levels, time limits, Windows noise list: `config/deploy_qc.json`.
- The VM installs from GitHub: push before a run. The line was about 0.5 to 2 MB/s, so an install takes hours, not minutes.
- First VM install, clean Windows 11, no models, no friend apps, with Ollama: 14:23 to 16:34 (python_env step 1536 s, Ollama 1.7 GB).
- A leftover that the `leftovers` step names is a fault of the installer's list (`tools/installer/manifest.py`): fix that, never add it to the noise list.
  Likely first ones: ffmpeg from winget (its folder and PATH entry), winget's own folders.
- `uninstall.ps1` must stay ASCII (Thai as \uXXXX inside `[regex]::Unescape('...')`).
- Never kill a running VBoxManage or a deploy_qc.py that talks to a VM: it hung VirtualBox's background service (2026-12-03). Let it end.
- `python qc/run_qc.py --help` starts a full QC, it does not print help.
- VM `mice-win11-test` (D:\VMs) is Gemini's own. Claude saved its state at 13:43 with the user's approval because it held 8 GB and QC waited for memory.
  Its state file is complete and VirtualBox shows it as saved. It has NOT been started again. A copy of its settings: `D:\mice_test_8k_list\vbox_backup`.

## Done
- see File status. Compared the backup branch `backup/local-main-64670ab4`: main already has all of it, nothing to port.

## Next
1. Wait for `_out/deploy_qc/live.txt` to show "files:". Check every 10 minutes at most, last lines only.
2. PASS: go on. PROBLEM: read the named step's json/log in that result folder, fix, scoped QC
   (`python qc/run_qc.py --quiet check_uninstall check_deploy_qc check_installer`), push, `python tools/deploy_qc.py clean`,
   run again detached: `python -u tools/deploy_qc.py run --ref claude/project-thread-8kdu4v --memory 6144 --wait`. At most 3 rounds.
3. One `--level full` run the same way. It needs about 45 GB on D: and hours of download. All-Jao is private: skipped with a warning is fine.
4. Add the numbers (date, setup, minutes of each step, leftovers, verdict) to `docs/experiments/experiment-records.md` and to the PR text.
5. `python tools/deploy_qc.py clean`, then start Gemini's VM again: `VBoxManage startvm mice-win11-test`.
6. Merge origin/main, full `python qc/run_qc.py --quiet` once. Green: delete this file, mark PR #341 ready, label `auto-merge`.
   Red: fix or write down what is red; never skip a check.
7. Write the final result in this task file (or the PR once this file is deleted): what passed, what was not tested.

## Blocked
- nothing (the VM run waits for other QC by itself)
