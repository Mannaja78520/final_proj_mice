# Install separate APOE Photobooth

Owner: codex:apoe-1203
Conversation: apoe-1203
Updated: 2026-12-03 19:27 +0700
Lease-until: 2026-12-03 20:12 +0700
Status: doing
Branch: codex/photobooth-release-1203
Plan: A64-12
Last commit: this checkpoint

## Goal
Add the separate APOE app to the one-command installer for other PCs, retaining its QR and admin/admin123 default.

## Doing now
User requests real tests. Test actual isolated Windows installer and generated Wi-Fi QR delivery; assess real Google Drive OAuth availability without exposing credentials. Existing batch QC driver is active, so avoid overlapping gates and heavy downloads.

## File status
Baseline: c99c61d3; promt.md is pre-existing and not ours. Other generated files changed during builds; preserve unrelated work.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/photobooth-apoe-1203.md | Handoff | doing | reviewed | this checkpoint |
| config/install.json | Pin APOE and configure setup | done | config parses; simulated fresh clone | this checkpoint |
| config/partners.json | Separate APOE partner | done | config parses | this checkpoint |
| tools/installer/apoe.py | Idempotent port and login adaptation | done | isolated test pass | this checkpoint |
| tools/installer/steps.py | Pinned clone and adapter integration | done | simulated fresh clone pass | this checkpoint |
| apps/photobooth-apoe/app.json | Hub tile | done | not run in live Hub | this checkpoint |
| apps/photobooth-apoe/index.html | Hub launcher | done | node syntax pass | this checkpoint |
| apps/photobooth/help/th.html | Thai Help | done | not run | this checkpoint |
| apps/photobooth/help/en.html | English Help | done | not run | this checkpoint |
| apps/photobooth/help/zh.html | Chinese Help | done | not run | this checkpoint |
| apps/photobooth/help/ja.html | Japanese Help | done | not run | this checkpoint |
| docs/INSTALL.md | Installation guidance | done | not run | this checkpoint |
| docs/systems.json | Assign app files | done | generator ran | this checkpoint |
| docs/systems/app-small.md | Generated system header | done | generator ran | this checkpoint |
| docs/systems/installer.md | Generated system header | done | generator ran | this checkpoint |
| docs/changelog/entries/2026-12-03-photobooth-apoe-install.md | Change entry | done | generator ran | this checkpoint |
| docs/CHANGELOG.md | Generated change log | done | generator ran | this checkpoint |
| qc/checks/check_installer.py | Adapter and fake setup assertions | pending | not run: another QC driver active | this checkpoint |
| docs/experiments/experiment-records.md | Setup and checks | done | records tests including two harness failures | this checkpoint |

## Facts found
- APOE origin 8e5491c contains desired QR/Drive flow; user confirmed. Main clone has a port guard that requires source adaptation. Adapter refuses unknown source and preserves an existing password and incompatible env.
- New install pins the commit, patches kiosk/delivery to 8131/8133, creates partner manifest and initializes private password only if absent. Setup runs upstream setup-local.ps1; first start initializes DB. The user can change the password without a reinstall resetting it.
- A local source clone test exercised real git clone + detached checkout and fake setup; one dispatch and safe rerun passed. Existing local APOE startup/login and 10 frontend plus 1 fake Drive tests passed earlier. No fresh-PC full installation or real phone/Drive test yet.
- Another batch QC process PID 28204 runs full QC child PID 63448, started 18:42; do not overlap or interrupt it. Build commands also touched other generated files; inspect ownership and do not commit unrelated changes.
- Existing main release task and pre-existing promt.md must remain intact.

## Next
1. After the other driver releases, run scoped check_installer, check_extensions, app_help and systems; correct failures; record raw results.
2. Verify installer and Hub launch on isolated Windows installation, then full QC via batch process, PR and release per rules. Rebuild MiceHub.exe for config changes.
3. Real phone scan and Google Drive OAuth remain unverified.

## Blocked
- Project QC queue occupied by an existing batch run; do not run a second driver. Public main installer does not yet include this unmerged change.
