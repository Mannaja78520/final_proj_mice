# Verify the configured Windows shortcuts in VM deployment QC

Owner: codex:01a24301
Conversation: 01a24301-892e-73b2-9239-5a6259644e1c
Lease-until: 2026-12-05 23:43 +0700
Status: doing
Updated: 2026-12-05 22:58 +0700
Branch: codex/vm-shortcut-check-1205
Last commit: this checkpoint
Plan: <plan ids, e.g. A45-11>

## Goal
Validate all configured Windows shortcuts in deploy QC.

## Doing now
Publish the scoped deploy QC improvement.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| tools/deploy_vm/guest.ps1 | Compare actual names with installed configuration | done | changed QC 279/0 | this checkpoint |
| qc/checks/check_deploy_qc.py | Probe the real PowerShell comparison | done | sabotage 1/1 | this checkpoint |
| docs/CHANGELOG.md | Generated changelog | done | changed QC | this checkpoint |
| docs/changelog/entries/2026-12-05-deploy-vm-shortcuts.md | Change entry | done | changed QC | this checkpoint |
| docs/experiments/experiment-records.md | Record checks and VM recovery outcome | done | observed results | this checkpoint |
| docs/systems/agents.md | Generated task registry | done | changed QC | this checkpoint |
| handoff/tasks/vm-shortcut-check-1205.md | Updated checkpoint | done | not run | this checkpoint |

## Done
- Accepted configured Hub and Lab shortcuts, rejected a missing Hub and an unexpected shortcut.
- Windows changed QC 279/0, sabotage 1/1.

## Next
- Run a fresh quick VM with the merged Winget and shortcut changes. Keep Python and OS differences visible.
