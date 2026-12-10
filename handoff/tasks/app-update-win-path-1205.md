# Keep Windows app setup paths with spaces intact

Owner: codex:01a24301
Conversation: 01a24301-892e-73b2-9239-5a6259644e1c
Lease-until: 2026-12-05 19:13 +0700
Status: doing
Updated: 2026-12-05 18:28 +0700
Branch: codex/app-update-win-path-1205
Last commit: this checkpoint
Plan: <plan ids, e.g. A45-11>

## Goal
Finish Windows app Update with setup paths that contain spaces.

## Doing now
Submit the verified patch for GitHub QC. RL remains last.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| main_python/app_update.py | Call absolute executables directly | done | changed QC and sabotage | this checkpoint |
| qc/checks/check_app_update.py | Check two paths containing spaces | done | 562/0; sabotage 1/1 | this checkpoint |
| docs/CHANGELOG.md | Rebuilt changelog | done | changed QC | this checkpoint |
| docs/changelog/entries/2026-12-05-app-update-windows-path.md | Fix entry | done | changed QC | this checkpoint |
| docs/systems/agents.md | Rebuilt handoff index | done | changed QC | this checkpoint |
| docs/experiments/experiment-records.md | Packaged failure and regression evidence | done | recorded | this checkpoint |
| handoff/tasks/app-update-win-path-1205.md | Updated checkpoint | done | not run | this checkpoint |

## Done
- Packaged Update exposed a Windows cmd.exe failure with a spaced executable path.
- Windows changed QC 562/0 and sabotage 1/1 with both paths containing spaces.

## Next
- Full QC on GitHub, then rebuild in a minimal Python environment and repeat packaged Update with throwaway Git repos.
