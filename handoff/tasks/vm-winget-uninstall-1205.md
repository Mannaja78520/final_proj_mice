# Run FFmpeg winget uninstall directly

Owner: codex:01a24301
Conversation: 01a24301-892e-73b2-9239-5a6259644e1c
Lease-until: 2026-12-05 22:12 +0700
Status: doing
Updated: 2026-12-05 21:27 +0700
Branch: codex/vm-winget-uninstall-1205
Last commit: this checkpoint
Plan: <plan ids, e.g. A45-11>

## Goal
Use native Winget launch for FFmpeg removal and retain the bounded wait.

## Doing now
Open the scoped PR and let GitHub run Full QC.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| uninstall.ps1 | Launch registered Winget commands directly | done | changed QC, sabotage | this checkpoint |
| qc/checks/check_uninstall.py | Require the native launcher and silent arguments | done | 331/0, sabotage 1/1 | this checkpoint |
| docs/CHANGELOG.md | Generated entry | done | changed QC | this checkpoint |
| docs/changelog/entries/2026-12-05-winget-uninstall-direct.md | Fix entry | done | changed QC | this checkpoint |
| docs/systems/agents.md | Generated task index | done | changed QC | this checkpoint |
| docs/experiments/experiment-records.md | Evidence from both VM runs and bounded retry | done | measured | this checkpoint |
| handoff/tasks/vm-winget-uninstall-1205.md | Checkpoint | done | not run | this checkpoint |

## Done
- The VM's recorded Winget command removed FFmpeg when invoked directly from PowerShell.
- Scoped changed QC 331/0, sabotage 1/1.

## Next
- Verify the new uninstaller on an isolated Windows VM.
- The shortcut count, delayed Python cleanup and OS-state differences are separate pending deploy checks.
