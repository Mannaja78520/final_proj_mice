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
