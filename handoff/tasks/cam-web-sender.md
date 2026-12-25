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
| File | Why | How it is checked |
| --- | --- | --- |
| apps/camera/cam_web.py | hold the pictures another device sends | qc/checks/check_camera_web.py |
| apps/camera/send.html | the page that sends a browser camera | fake-camera browser test, web_look |
| apps/camera/app.js | show the address of the send page | web_look, layout shift harness |
| apps/camera/index.template.html | place for that address | web_look, 360/390/1280 px |
| apps/camera/index.html | built from the template | python tools/build_web.py |
| apps/camera/cam_sources.py | list web: cameras | check_camera_web |
| apps/camera/cam_stream.py | web: pictures need login from other machines | check_camera_web |
| apps/camera/help/en.html | Help for the new feature | Help parity check, web_look |
| apps/camera/help/th.html | same, Thai | Help parity check, web_look |
| apps/camera/help/ja.html | same, Japanese | Help parity check, web_look |
| apps/camera/help/zh.html | same, Chinese | Help parity check, web_look |
| apps/camera/lang/th.json | words of the new screens | language check |
| apps/camera/lang/ja.json | words of the new screens | language check |
| apps/camera/lang/zh.json | words of the new screens | language check |
| main_python/hub_https.py | HTTPS door so a browser may open its camera | check_camera_web |
| main_python/main.py | start the HTTPS door | check_camera_web, check_hub |
| main_python/hub_api_cameras.py | receive frames, give the address | check_camera_web |
| main_python/hub_auth.py | sending needs login | need_login check |
| main_python/api_index.json | generated API list | api_index check |
| docs/HUB_API.md | document the new API | api check |
| docs/systems.json | ownership of the new files | check_systems |
| docs/systems/app-camera.md | generated from systems.json | check_systems |
| docs/systems/hub-media.md | generated from systems.json | check_systems |
| docs/systems/qc.md | generated from systems.json | check_systems |
| qc/checks/check_camera_web.py | test of the feature | run itself |
| docs/CHANGELOG.md | generated change log | check_changelog |
| docs/changelog/entries/2026-12-25-cam-web-sender.md | change log entry | check_changelog |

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
- Review 2026-12-25 by Gemini (Codex out of quota): timeout, key mode, cert age, fullmatch, double Start fixed; re-review approves (its one note is already met: do_handshake_on_connect=False).
- Feature commit: feature, check_camera_web, help and words in 4 languages. Fake-camera browser test (Edge): send, watch, stop, no page errors.

## Next
1. Follow CI on PR 718 (ready, auto-merge).
2. After merge: rebuild MiceHub.exe and restart the Hub only after checking with the CCTV thread; try with a real second notebook (not done).

## Blocked
- nothing
