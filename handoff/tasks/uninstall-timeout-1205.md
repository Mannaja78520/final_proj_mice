# Bound the wait for a stuck Windows uninstaller

Owner: codex:01a24301
Conversation: 01a24301-892e-73b2-9239-5a6259644e1c
Lease-until: 2026-12-05 05:34 +0700
Status: doing
Updated: 2026-12-05 04:49 +0700
Branch: codex/uninstall-timeout-1205
Last commit: this checkpoint
Plan: <plan ids, e.g. A45-11>

## Goal
<the user's ask, in their words if possible>

## Doing now
PR #373: Linux package setup now refreshes indexes and stops on repeated failure. Changed QC 2401/0; sabotage 1/1. Push the fix and verify GitHub Full QC.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| uninstall.ps1 | Cap tool wait and report unfinished removal | done | Windows QC and sabotage | this checkpoint |
| qc/checks/check_uninstall.py | Fake stalled Git regression | done | 32/0, sabotage 1/1 | this checkpoint |
| main_python/web/help/parts/install.html | Describe tool timeout | done | changed QC pending | this checkpoint |
| main_python/web/help.html | Rebuilt Help | done | changed QC pending | this checkpoint |
| shared/web/lang/help/th.json | Thai Help | done | changed QC pending | this checkpoint |
| shared/web/lang/help/zh.json | Chinese Help | done | changed QC pending | this checkpoint |
| shared/web/lang/help/ja.json | Japanese Help | done | changed QC pending | this checkpoint |
| docs/changelog/entries/2026-12-05-uninstall-timeout.md | Fix entry | done | changed QC pending | this checkpoint |
| docs/CHANGELOG.md | Rebuilt changelog | done | changed QC pending | this checkpoint |
| docs/experiments/experiment-records.md | VM receipt and regression evidence | done | archived receipt read | this checkpoint |
| handoff/tasks/uninstall-timeout-1205.md | Record evidence and remaining VM verification | done | not run | this checkpoint |

| .github/workflows/full-qc.yml | Refresh APT per retry and fail at setup | done | changed QC and sabotage; Linux pending | this checkpoint |
| qc/checks/check_ci_shards.py | Guard Linux dependency setup | done | 2401/0 and 1/1 | this checkpoint |
| docs/changelog/entries/2026-12-05-qc-apt-refresh.md | CI setup entry | done | changed QC | this checkpoint |
| docs/systems/agents.md | Generated task registry | done | changed QC | d3c37f7e |

## Facts found
- PR #341 merged. The later Gemini quick run timed out at uninstall (125.2 min elapsed, 120 min threshold). Screenshot shows a Python firewall prompt but does not establish root cause.
- Start-Process -Wait in Remove-Tools waits on descendants without a deadline.

## Done
- Windows check_uninstall 32/0. Removing the bounded wait was caught and the original passed again.
- Photobooth and APOE work are excluded by user request.

## Next
- Verify the pushed build on a fresh quick VM with --no-friend-apps, then record the result.
