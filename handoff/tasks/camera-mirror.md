# Mirror switch per camera, at the source picture

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 19:25 +0700
Branch: claude/camera-mirror
Last commit: fb405ad7
Plan: camera-mirror

## Goal
"ที่ต้องเพิ่มคือปุ่ม mirror ให้กดกลับภาพ สำหรับภาพตั้งต้นก่อนเข้าไปประมวลผล" (user 2026-12-25): a button that
flips a camera's picture left to right at the source, so viewing, recognition, face boxes and saved pictures match.

## Requirements and decisions
- Applied at the source, before any processing (user, 2026-12-25, project thread).
- Per camera, off by default; login needed (claude, 2026-12-25; reversible).
- Face features stay in the face app; the camera page only shows the picture (user, 2026-12-25).
- Not covered: ESP32 boards (their firmware has CAM HMIRROR) and browser/phone cameras.

## Plan
Goal: one mirror switch per camera, applied where the hub reads the camera, so every consumer gets the same picture.
1. apps/camera/cam_relay.py: add ffmpeg hflip in turned(), after the mount turn; a change restarts the reader.
2. apps/camera/cam_sources.py: keep the setting per camera; main_python/hub_api_cameras.py: POST /api/cameras/mirror
   (login needed); main_python/api_index.json and docs/HUB_API.md are generated from it.
3. apps/camera/app.js and index.html: checkbox on the camera card; watch.html: Mirror button; lang/th.json,
   lang/zh.json, lang/ja.json and help/en.html, help/th.html, help/zh.html, help/ja.html in four languages.
   main_python/hub_auth.py: /api/cameras/mirror and /api/cameras/turn join GATED_POST (turn had the same gap).
4. Checks: qc/checks/check_camera_hub.py and qc/checks/check_camera_need_login.py (401 while logged out, tick put back),
   docs/CHANGELOG.md, docs/changelog/entries/2026-12-25-camera-mirror.md, docs/changelog/looks/camera-mirror.json,
   docs/experiments/experiment-records.md, run_qc --changed, web look at phone and desktop width.
Risks: recognition on a mirrored face (measured on simulated shots), the reader restart, ESP32 and web cameras are not covered.

## Doing now
Verifying and delivering the switch: apps/camera/ (cam_relay.py, cam_sources.py, app.js, index.html,
watch.html, lang/, help/), main_python/hub_api_cameras.py, qc/checks/check_camera_hub.py, docs/.

## File status
Baseline: fb405ad7

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/cam_relay.py` | hflip in the one hub ffmpeg reader | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/cam_sources.py` | keep mirror per camera | done | check_camera_hub and --changed QC | this checkpoint |
| `main_python/hub_api_cameras.py` | POST /api/cameras/mirror | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/app.js` | checkbox on the camera card | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/index.html` | generated | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/watch.html` | Mirror button | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/lang/th.json` | new strings | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/lang/zh.json` | new strings | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/lang/ja.json` | new strings | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/help/en.html` | Mirror section | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/help/th.html` | Mirror section | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/help/zh.html` | Mirror section | done | check_camera_hub and --changed QC | this checkpoint |
| `apps/camera/help/ja.html` | Mirror section | done | check_camera_hub and --changed QC | this checkpoint |
| `main_python/hub_auth.py` | mirror and turn need the login | done | check_camera_hub, --changed QC | this checkpoint |
| `qc/checks/check_camera_need_login.py` | mirror 401 checks | done | --changed QC | this checkpoint |
| `docs/CHANGELOG.md`, `docs/changelog/entries/2026-12-25-camera-mirror.md`, `docs/changelog/looks/camera-mirror.json` | change log and web proof | done | --changed QC | this checkpoint |
| `docs/experiments/experiment-records.md` | mirrored recognition numbers | done | numbers from the run of 2026-12-25 | this checkpoint |
| `qc/checks/check_camera_hub.py` | mirror checks | done | check_camera_hub and --changed QC | this checkpoint |
| `docs/HUB_API.md` | generated | done | check_camera_hub and --changed QC | this checkpoint |
| `main_python/api_index.json` | generated | done | check_camera_hub and --changed QC | this checkpoint |

## Facts found
- apps/camera/cam_relay.py turned() is the one place every USB/added camera picture passes.

## Done
- Code, Help (4 languages), tests written.

## Next
1. QC, web look, PR.

## Blocked
- nothing

## Plan review
- Round 1, gemini: CHANGES
  - 1. **Missed file & broken login gate**: [camera-mirror.md](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/handoff/tasks/camera-mirror.md) requires login for `POST /api/cameras/mirror`, but [main.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/main_python/main.py#L2178) enforces auth via `hub_auth.gated()` and `"/api/cameras/mirror"` is missing from `GATED_POST` in [hub_auth.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/main_python/hub_auth.py#L135-L139) (same gap as `/api/cameras/turn`), so unauthenticated LAN callers can flip cameras and restart ffmpeg.
  - 2. **Missing logged-out API test**: [check_camera_hub.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/qc/checks/check_camera_hub.py#L206-L222) only posts `/api/cameras/mirror` after `F.login(base)` (line 105) and never asserts `401` while logged out, which let the missing auth gate pass.
  - 3. **Missing 401 UI test**: [check_camera_need_login.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/qc/checks/check_camera_need_login.py#L61-L88) checks `needLogin` on every other card control (`.face`, `.vcam`, `.turn`, `.rm`, `.use-old`) but omits `.mirror` and reverting `mirror.checked` on `401`.
  - 4. **Incomplete file list**: [camera-mirror.md](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/handoff/tasks/camera-mirror.md) omits [hub_auth.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/main_python/hub_auth.py), [check_camera_need_login.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/qc/checks/check_camera_need_login.py), and the changelog/look files ([CHANGELOG.md](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/docs/CHANGELOG.md#L50-L54)).
- Round 2, gemini: CHANGES
  - Round 1 #1 ([hub_auth.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/main_python/hub_auth.py#L139)) and #3 ([check_camera_need_login.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/qc/checks/check_camera_need_login.py#L63-L93)) are fixed in code, but these gaps remain open and unanswered in `## Plan review`:
  - 1. **Missing logged-out API test (Round 1 #2 still unfixed)**: [check_camera_hub.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/qc/checks/check_camera_hub.py#L101-L105) still asserts `401` only on `/api/cameras/add` and posts `/api/cameras/mirror` (lines 207-225) and `/api/cameras/turn` (lines 192-204) only after `F.login(base)`, so nothing tests the auth gate on `/api/cameras/mirror`.
  - 2. **Stale plan and file status (Round 1 #4 still unfixed)**: [camera-mirror.md](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/handoff/tasks/camera-mirror.md#L25-L58) still omits [hub_auth.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/main_python/hub_auth.py), [check_camera_need_login.py](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/qc/checks/check_camera_need_login.py), [CHANGELOG.md](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/docs/CHANGELOG.md#L50-L53), and [camera-mirror.json](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/docs/changelog/looks/camera-mirror.json) from `## Plan` and `## File status`, and leaves Round 1 unanswered in `## Plan review`.
  - 3. **Unrecorded experiment numbers**: [CHANGELOG.md](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/docs/CHANGELOG.md#L52) and `## Plan` cite a 126-person / 375-shot mirrored-face recognition trial (`374/375 vs 375/375`, mean `0.865 vs 0.848`), which is not recorded in [experiment-records.md](file:///E:/final_proj/MICE/mice_system/.staging/camera-mirror/docs/experiments/experiment-records.md#L4416-L4470).
- Answer, claude: round 1 #1-#4 and round 2 #1-#3 are all fixed: the login gate for mirror and turn, the logged-out 401 checks, the tick-put-back check, the full file list, and the experiment record.
- Plan decision: claude - no point of disagreement is left after two rounds; every finding was accepted and fixed.
