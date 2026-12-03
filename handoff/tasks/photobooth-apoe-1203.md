# Install separate APOE Photobooth

Owner: codex:apoe-1203
Status: doing
Branch: codex/photobooth-release-1203
Last commit: this checkpoint

## Goal
Install Photobooth-APOE as a separate app, use its existing QR/Drive delivery, admin/admin123.

## Doing now
Finish isolated setup, start and verify app and Hub integration; record tests.

## File status
Baseline: 546f932f. Existing promt.md modification is not ours.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| handoff/tasks/photobooth-apoe-1203.md | Task handoff | doing | not run | this checkpoint |

## Facts found
- APOE origin HEAD 8e5491c cloned at .local/photobooth-apoe/app; Drive delivery is part of 515f00e. User confirmed this is the intended QR implementation.
- Local clone changes: instance_guard.py and start-studio.ps1 use 8131/8133, START-WEB-APP.cmd shows 8131. Private password file initialized. No upstream changes published.
- Hub is stopped. Added local partner and wrapper through Extensions API to main_python/extensions.json; manifests and wrapper are under .local/photobooth-apoe. Not yet verified in running Hub.
- Setup runs in session 16756, downloading locked dependencies. No user data copied.
- Existing main release task remains in handoff/tasks/photobooth-release-1203.md; preserve it and promt.md.

## Done
- Cloned APOE, configured separate ports and local login, registered local Hub entries.

## Next
1. Finish setup and start via scripts/start-studio.ps1; verify health, login, QR and Hub entry.
2. Record verification and make integration durable, Help/installer as appropriate.

## Blocked
- Nothing.
