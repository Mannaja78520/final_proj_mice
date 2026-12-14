# Hide leftover terminal spawns in watchdog and QC ensure

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a73ffcb8-3d44-4292-9eea-7caf2fb8b6b8
Lease-until: 2026-12-14 18:13 +0700
Status: doing
Waiting-for:
Updated: 2026-12-14 17:33 +0700
Branch: gemini/hide-terminal-spawns-1214
Last commit: 24b3c461
Plan: -

## Goal
Stop leftover terminal / PowerShell windows from popping up when no work is running: remove stuck `MiceEnsureQC40572`, make `rc_watchdog.ps1` and `rc_watchdog_install.ps1` launch processes without console windows, sweep stale `MiceEnsureQC*` tasks in `check_pc_assistant_ensure.py`, and launch `Claude key guard.lnk` via `pythonw.exe` + `CREATE_NO_WINDOW`.

## Requirements and decisions
- 2026-12-14 (user): Delete stuck `MiceEnsureQC40572` task, fix `rc_watchdog.ps1` (`python` -> `ProcessStartInfo` `CreateNoWindow`), fix `rc_watchdog_install.ps1` (`-Script` tasks also use `pythonw.exe` + `CREATE_NO_WINDOW`), sweep stale `MiceEnsureQC*` tasks in `check_pc_assistant_ensure.py`, and update `Claude key guard.lnk` on this PC to use `pythonw.exe` + `CREATE_NO_WINDOW`.

## Doing now
Running `python qc/run_qc.py --changed --quiet`, then committing, pushing `gemini/hide-terminal-spawns-1214`, and opening PR with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b887052e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | 24b3c461 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-hide-terminal-spawns.md` | - | added | not run | 24b3c461 |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `qc/checks/check_pc_assistant_ensure.py` | - | modified | not run | 24b3c461 |
| `tools/rc_watchdog.ps1` | - | modified | not run | 24b3c461 |
| `tools/rc_watchdog_install.ps1` | - | modified | not run | 24b3c461 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `tools/rc_watchdog.ps1:288` - used `Start-Process -FilePath "python" ... -WindowStyle Hidden`, which creates a console window before hiding it; replaced with `System.Diagnostics.ProcessStartInfo` (`UseShellExecute = $false`, `CreateNoWindow = $true`).
- `tools/rc_watchdog_install.ps1:21` - `-Script` branch used `powershell.exe` directly instead of `pythonw.exe` + `CREATE_NO_WINDOW` (`0x08000000`).
- `qc/checks/check_pc_assistant_ensure.py:40` - `MiceEnsureQC<pid>` could be left behind if a QC run was killed before `finally:`; added `_sweep_stale_qc_tasks()`.

## Done
- Deleted stuck `MiceEnsureQC40572` Scheduled Task on this PC.
- Updated `Claude key guard.lnk` in Startup to launch via `pythonw.exe` with `creationflags=0x08000000`.

## Next
1. Finish `python qc/run_qc.py --changed --quiet`, commit, push, open PR, label `auto-merge`.

## Blocked
- nothing
