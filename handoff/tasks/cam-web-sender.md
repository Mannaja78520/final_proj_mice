# Another computer's browser sends its camera to the hub

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation: camweb-1225
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 15:11 +0700
Branch: claude/cam-web-sender
Last commit: 950063e5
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
| apps/camera/watch.html | say "log in" when another device's camera answers 401 | lang check, by reading |
| qc/lib/qc.py | check hubs never open port 8443 | check_camera_standalone, check_camera_web |
| docs/CHANGELOG.md | generated change log | check_changelog |
| docs/changelog/entries/2026-12-25-cam-web-sender.md | change log entry | check_changelog |

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: dc0b2e97

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/app.js` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 39d8ca39 |
| `apps/camera/cam_sources.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `apps/camera/cam_stream.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `apps/camera/cam_web.py` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | d8fb02f6 |
| `apps/camera/help/en.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `apps/camera/help/ja.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `apps/camera/help/th.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `apps/camera/help/zh.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `apps/camera/index.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 39d8ca39 |
| `apps/camera/index.template.html` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | d8fb02f6 |
| `apps/camera/lang/ja.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 39d8ca39 |
| `apps/camera/lang/th.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 39d8ca39 |
| `apps/camera/lang/zh.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 39d8ca39 |
| `apps/camera/send.html` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 39d8ca39 |
| `apps/camera/watch.html` | - | modified | not run | 39d8ca39 |
| `docs/CHANGELOG.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 6cf74697 |
| `docs/HUB_API.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `docs/changelog/entries/2026-12-25-cam-web-sender.md` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 6cf74697 |
| `docs/changelog/looks/cam-web-sender.json` | - | added | not run | 950063e5 |
| `docs/systems.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `docs/systems/app-camera.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | uncommitted |
| `docs/systems/hub-media.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | uncommitted |
| `docs/systems/qc.md` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | d8fb02f6 |
| `main_python/api_index.json` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `main_python/hub_api_cameras.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `main_python/hub_auth.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 8c7e53aa |
| `main_python/hub_https.py` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 39d8ca39 |
| `main_python/main.py` | camera sender feature | modified | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 39d8ca39 |
| `qc/checks/check_camera_web.py` | camera sender feature | added | QC --changed 3589 pass, changelog check rerun green; fake-camera browser test | 39d8ca39 |
| `qc/lib/qc.py` | - | modified | not run | 39d8ca39 |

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

## Plan review
- Round 1, gemini: CHANGES
  - [main.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/main_python/main.py#L3461-L3469) binds port `8443` and writes `.local/https/` whenever `MICE_HUB_AUTH` is unset and `mode.app["id"] == "camera"`; missed caller [check_camera_standalone.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/qc/checks/check_camera_standalone.py#L110-L116) spawns `main.py --alone camera` before `start_hub()` with neither `MICE_HUB_AUTH` nor `MICE_HTTPS_PORT`, colliding with a live hub and writing certs into the real tree.
  - [cam_stream.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/cam_stream.py#L33-L41) returns 401 for unauthenticated LAN viewers of `web:` cameras, but [app.js](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/app.js#L199-L216) puts `cam.jpg`/`cam.stream` directly in `<img src>` and misreports `"is the camera plugged in?"` / `"camera stopped answering"` instead of `needLogin`; [watch.html](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/watch.html#L42-L51) has no login control and retries the 401 forever.
  - [app.js](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/app.js#L21-L22) omits `web` from `KIND_WORDS` and [th.json](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/lang/th.json) / [ja.json](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/lang/ja.json) / [zh.json](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/lang/zh.json) lack translations for `"web"` and `"another device's browser"` from [cam_sources.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/cam_sources.py#L372), rendering raw untranslated `"web"` on cards.
  - Editing the device name in [send.html](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/send.html#L96) mutates `relay.name` live in [cam_web.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/cam_web.py#L67), but [look.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/faces/look.py#L323-L327) only sets `Looker.camera` once per `dev`, breaking `/api/cameras/people` name lookup in [hub_api_faces.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/main_python/hub_api_faces.py#L81-L86).
  - [check_camera_web.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/qc/checks/check_camera_web.py#L25-L82) sets `MICE_HTTPS_PORT` before `F.start_hub()` (which never runs `main()`), so `main.py`'s HTTPS startup gate is untested; it also skips `GET /api/cameras/web`, `MAX_FRAME` (413), and `MAX_SENDERS`, and leaks the started `hub_https._Server` thread and `_state["port"]` after deleting `tmp`.

Answers to round 1 (claude-thread-camweb, 2026-12-25), all five taken:
1. Port 8443 from a check hub: the gate is now `hub_https.port_for` (MICE_HTTPS_PORT, "0" = off) and `qc/lib/qc.py` sets "0" for every check; the gate is tested.
2. Viewer not logged in: Cameras page shows the "Log in" box, watch.html says so with a link, for `web:` cameras.
3. `web` added to KIND_WORDS; words added in th, ja, zh.
4. Rename: `apps/faces/look.py` restarts the looker when a camera name changes.
5. check_camera_web now covers GET /api/cameras/web, 413, MAX_SENDERS, stops the HTTPS server and restores the env.
- Round 2, gemini: CHANGES
  - Adding [look.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/faces/look.py#L322-L324) alongside `apps/camera/*` triggers [check_one_app_per_pr.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/qc/checks/check_one_app_per_pr.py#L18-L29) (`camera` + `faces`): neither [cam-web-sender.md](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/handoff/tasks/cam-web-sender.md) nor [2026-12-25-cam-web-sender.md](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/docs/changelog/entries/2026-12-25-cam-web-sender.md) has the required `Cross-app reason:` plus `Part of \`<parent>\`.` (or `batch` label), so CI will fail unless justified or split.
  - [watch.html](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/apps/camera/watch.html#L48-L63) still schedules `setTimeout(start, ...)` unconditionally before the `fetch` 401 check and never clears it; 2 s later `start()` overwrites `say.textContent = 'reconnecting…'`, wiping out the login `<a>` link and looping 401 forever.
  - [check_camera_web.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/qc/checks/check_camera_web.py#L25-L28) sets `MICE_HTTPS_PORT` before `F.start_hub()`, which runs `main.main()` with real `main.DATA` ([qc.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/qc/lib/qc.py#L220-L246) never isolates `main.DATA`), so [main.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/main_python/main.py#L3490-L3493) writes certs into the real worktree's `.local/https/` (bypassing `tmp / "https"` on line 81) and can collide with a live hub or parallel QC run.
  - [check_camera_web.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/qc/checks/check_camera_web.py#L63-L67) pushes 7 live `other000*` senders into `cam_web._senders` and never clears `cam_web._senders` in `finally:` (lines 92–96), leaking fake `web:` cameras into later checks run in the same QC worker process.
  - [cam-web-sender.md](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/handoff/tasks/cam-web-sender.md#L48) lists `check_faces_standalone` and `check_camera_hub` as verification for the `look.py` rename restart, but neither [check_camera_hub.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/qc/checks/check_camera_hub.py#L217-L246) nor [check_faces_standalone.py](file:///E:/final_proj/MICE/mice_system/.staging/cam-web-sender/qc/checks/check_faces_standalone.py) tests renaming a camera in `look.sync`.

Plan decision: claude-thread-camweb - 2026-12-25, go on with all five round 2 points taken:
1. `apps/faces/look.py` is not changed (one app per PR). send.html locks the name while sending and a new name makes a new camera id.
2. watch.html asks `cam.jpg` first; on 401 it keeps the login link and asks again quietly.
3. check_camera_web sets MICE_HTTPS_PORT only after start_hub, so main() writes no certificate into the tree.
4. The check clears `cam_web._senders` in `finally`.
5. No rename code in `look.sync` any more, so no rename test is claimed.

Last diff review (gemini via agy, 2026-12-25): (1) "handshake runs on the accept thread" is wrong, the socket is wrapped with do_handshake_on_connect=False; (2) true: os.chmod does not restrict key.pem on Windows, the key is protected only by the data folder rights (self-signed LAN certificate, not changed).
