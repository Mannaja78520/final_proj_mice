# Camera app: remember live view, share and faces per physical camera

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: d3d6299e-bd20-4ace-9a1f-ce32aff654dd
Lease-until: 2026-12-23 19:33 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 18:48 +0700
Branch: claude/camera-keep-on
Last commit: -
Plan: -

## Goal
On the Cameras page, keep live view, virtual camera and face recognition on by itself, chosen per physical camera; a second camera of the same model starts fresh, a returning camera gets its own settings back.

## Requirements and decisions
- 2026-12-23, user in project thread: per-camera toggles; identify by serial and anything else available.
- 2026-12-23, user accepted the recommendations: one virtual camera at a time; identity = real USB serial, else USB port (with "use the old settings" button), phone cameras by their Windows id; the card ticks are the settings, a new camera starts off; virtual camera and faces start at boot, live view when the page opens; camera app only.

## Doing now
Open the PR, follow CI to merge.

## File status
Baseline: 066cf058

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/cam_identity.py` | camera identity keys | done | check_camera_keep; real cameras | this checkpoint |
| `apps/camera/cam_sources.py` | per-camera switches | done | check_camera_keep | this checkpoint |
| `apps/camera/cam_relay.py` | open twin by path | done | changed QC | this checkpoint |
| `main_python/cam_caps.py` | keep same-name cameras | done | check_camera_keep | this checkpoint |
| `main_python/hub_api_cameras.py` | keeper, live and use-old routes | done | check_camera_keep; not run on hardware | this checkpoint |
| `main_python/main.py` | start keeper | done | not run on hardware | this checkpoint |
| `main_python/hub_auth.py` | login gate for new routes | done | changed QC | this checkpoint |
| `apps/camera/app.js` | auto live, use-old buttons | done | page proof 360/768/1440 th,en with mock cameras | this checkpoint |
| `apps/camera/index.html` | generated page | done | changed QC | this checkpoint |
| `apps/camera/help/en.html` | help | done | changed QC | this checkpoint |
| `apps/camera/help/th.html` | help | done | changed QC | this checkpoint |
| `apps/camera/help/zh.html` | help | done | changed QC | this checkpoint |
| `apps/camera/help/ja.html` | help | done | changed QC | this checkpoint |
| `apps/camera/lang/th.json` | strings | done | changed QC | this checkpoint |
| `apps/camera/lang/zh.json` | strings | done | changed QC | this checkpoint |
| `apps/camera/lang/ja.json` | strings | done | changed QC | this checkpoint |
| `apps/camera/style.css` | long names wrap | done | agent-browser worst case 360px | this checkpoint |
| `qc/checks/check_camera_keep.py` | new check | done | pass | this checkpoint |
| `main_python/api_index.json` | generated | done | changed QC | this checkpoint |
| `docs/HUB_API.md` | generated | done | changed QC | this checkpoint |
| `docs/CHANGELOG.md` | generated | done | changed QC | this checkpoint |
| `docs/changelog/entries/2026-12-23-camera-keep-on.md` | entry | done | changed QC | this checkpoint |
| `docs/systems/app-camera.md` | generated | done | changed QC | this checkpoint |
| `docs/systems/hub-media.md` | generated | done | changed QC | this checkpoint |
| `docs/systems/qc.md` | generated | done | changed QC | this checkpoint |

## Facts found
- The running hub uses the main checkout; after merge it needs a pull and restart.

## Done
- agent-browser + break-ui worst case at 360px: fixed use-old ReferenceError and long-name overflow.
- Changed QC 2508 passed, 0 failed (2026-12-23).

## Next
1. PR, CI, merge, then update the PC's hub.

## Blocked
- nothing
