# Shared camera: 30 fps and 50 Hz anti-flicker

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 20:57 +0700
Branch: claude/cam-smooth
Last commit: 81e6c3a6
Plan: -

## Goal
Shared camera is not smooth (OBS does better) and shows grey bands like a power dip (user 2026-12-24).

## Requirements and decisions
- 2026-12-24 (chat): smooth like OBS, 30 fps when the camera can; fix the grey bands. FHD Camera only for tests; do not restart the running hub while gacha is being tested.

## Doing now
Open the PR; verify on the real camera after the main hub restarts.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ca97bdd1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/cam_relay.py` | - | modified | not run | db674744 |
| `config/camera_profiles.json` | - | modified | not run | db674744 |
| `config/faces.json` | - | modified | not run | db674744 |
| `docs/CHANGELOG.md` | - | modified | not run | db674744 |
| `docs/changelog/entries/2026-12-24-cam-smooth.md` | - | added | not run | db674744 |
| `docs/experiments/experiment-records.md` | - | modified | not run | db674744 |
| `qc/checks/check_cam_caps.py` | - | modified | not run | db674744 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Low frame rate cause: `config/faces.json` pcCamera.run capped the hub at fps=10; the FHD camera offers 30.
- Grey bands: not reproduced in a 30 s capture. Camera anti-flicker was 60 Hz (UVC IAMVideoProcAmp property 13 = 2); set to 50 Hz on this PC on 2026-12-24.

## Done
- Commits db674744 and 81e6c3a6. Offline benchmark 1280x720: 10 to 30 new pictures/s; 4K stays at 10. Numbers in docs/experiments/experiment-records.md.
- QC --changed: 1254 passed, 1 failed (changelog entry was untracked then). The run after committing it had not finished at this checkpoint.

## Next
1. `python qc/run_qc.py --changed --quiet`; when green, open a ready PR with label auto-merge and follow it to merge.
2. Not tested on the real camera: needs the main hub (port 8642) restarted, only after the gacha testing is finished.
3. Ask the user whether the grey bands are gone.

## Blocked
- Real-camera test: main hub restart. Otherwise nothing.
