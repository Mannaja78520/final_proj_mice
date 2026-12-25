# Another computer's browser sends its camera to the hub

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude-thread-camweb
Kind: project
Conversation: camweb-1225
Lease-until: 2026-12-25 14:08 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 13:39 +0700
Branch: claude/cam-web-sender
Last commit: 38f73602
Plan: -

## Goal
ทำให้ใช้กล้องจากเครื่องที่เข้ามาในเว็บได้ (LAN เดียวกัน): another computer's browser sends its camera to the hub; watch it and who is in it from other devices, local only.

## Requirements and decisions
- 2026-12-25, user (project thread): as above, like the phone camera, a notebook left in place.
- 2026-12-25, coordinator: HTTPS needed for the browser camera; login to see the picture and names; LAN only; reuse the camera app; do not restart the Hub without checking; no phone camera in tests.
- Choice by claude: self-signed HTTPS on port 8443, sender login = hub login, web camera appears in the camera list as web:<id>.

## Doing now
apps/camera/cam_web.py + send.html, hub_https.py, cam_sources/cam_stream/hub_api_cameras/hub_auth, qc check, help, changelog.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 63a4fd4f

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/app.js` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/cam_sources.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/cam_stream.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/cam_web.py` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/help/en.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/help/ja.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/help/th.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/help/zh.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/index.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/index.template.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/lang/ja.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/lang/th.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/lang/zh.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `apps/camera/send.html` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `docs/CHANGELOG.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `docs/HUB_API.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `docs/changelog/entries/2026-12-25-cam-web-sender.md` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `docs/systems.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `docs/systems/app-camera.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `docs/systems/hub-media.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `docs/systems/qc.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `main_python/api_index.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `main_python/hub_api_cameras.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `main_python/hub_auth.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `main_python/hub_https.py` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `main_python/main.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |
| `qc/checks/check_camera_web.py` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 38f73602 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- main_python/hub_https.py - second HTTPS door with a self-signed cert (openssl from Git), same Handler.
- apps/camera/cam_stream.py `_private` - web: pictures need login from other machines.

## Done
- 38f73602: feature, check_camera_web, help and words in 4 languages. Fake-camera browser test (Edge): send, watch, stop, no page errors.

## Next
1. Independent review, then PR ready + auto-merge; follow CI.
2. After merge: rebuild MiceHub.exe and restart the Hub only after checking with the CCTV thread; try with a real second notebook (not done).

## Blocked
- nothing
