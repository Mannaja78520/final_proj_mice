# Install separate APOE Photobooth

Owner: codex:apoe-1203
Updated: 2026-12-03 19:14 +0700
Lease-until: 2026-12-03 19:59 +0700
Conversation:
Status: doing
Branch: codex/photobooth-release-1203
Last commit: this checkpoint

## Goal
Install Photobooth-APOE separately, use its existing QR/Drive delivery, admin/admin123.

## Doing now
Implement pinned APOE clone, independent ports, local admin bootstrap and Hub entry in one-command installer; preserve existing installations.

## File status
Baseline: 546f932f. Existing promt.md modification is not ours.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/photobooth-apoe-1203.md | Task handoff | done | review | this checkpoint |
| docs/experiments/experiment-records.md | Verification record | done | measured local tests | this checkpoint |

## Facts found
- User confirmed APOE's own QR implementation is the requested one. Origin HEAD 8e5491c cloned at .local/photobooth-apoe/app; Drive delivery in 515f00e.
- Local clone changes: instance_guard.py and start-studio.ps1 use 8131/8133; START-WEB-APP.cmd shows 8131; private password file initialized. No upstream changes published.
- Added local partner and wrapper through Extensions to main_python/extensions.json. Manifests and wrapper under .local/photobooth-apoe; Hub was stopped during this change.
- Existing main release task remains in handoff/tasks/photobooth-release-1203.md; preserve it and promt.md.

## Done
- Setup, production build and startup completed. Health and paired admin login returned 200. Frontend delivery 10/10; Drive integration 1/1 with test doubles; Extensions reports installed and visible. Details in docs/experiments/experiment-records.md.
- Started browser pairing using start-studio.ps1; app runs on 8131, delivery on 8133.

## Next
1. Test Hub UI and real phone QR when available; connect Google Drive through OAuth if desired.
2. Make installer and Hub integration durable beyond this PC, with Help parity and applicable QC; local clone and registration currently live in ignored machine-specific paths.

## Blocked
- Real Google Drive delivery needs a user Google account and OAuth credentials.

