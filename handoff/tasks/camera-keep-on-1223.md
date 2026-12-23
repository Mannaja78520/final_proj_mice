# Camera app: remember live view, share and faces per physical camera

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: d3d6299e-bd20-4ace-9a1f-ce32aff654dd
Lease-until: 2026-12-23 19:42 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 18:57 +0700
Branch: claude/camera-keep-on
Last commit: 80210ee2
Plan: -

## Goal
On the Cameras page, keep live view, virtual camera and face recognition on by itself, chosen per physical camera; a second camera of the same model starts fresh, a returning camera gets its own settings back.

## Requirements and decisions
- 2026-12-23, user in project thread: per-camera toggles; identify by serial and anything else available.
- 2026-12-23, user accepted the recommendations: one virtual camera at a time; identity = real USB serial, else USB port (with "use the old settings" button), phone cameras by their Windows id; the card ticks are the settings, a new camera starts off; virtual camera and faces start at boot, live view when the page opens; camera app only.

## Doing now
Open the PR, follow CI to merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 192b6cb6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/app.js` | auto live, use-old buttons | modified | page proof 360/768/1440 th,en with mock cameras | e4c82442 |
| `apps/camera/cam_identity.py` | camera identity keys | added | check_camera_keep; real cameras | 30219c26 |
| `apps/camera/cam_relay.py` | open twin by path | modified | changed QC | 30219c26 |
| `apps/camera/cam_sources.py` | per-camera switches | modified | check_camera_keep | 30219c26 |
| `apps/camera/help/en.html` | help | modified | changed QC | 30219c26 |
| `apps/camera/help/ja.html` | help | modified | changed QC | 30219c26 |
| `apps/camera/help/th.html` | help | modified | changed QC | 30219c26 |
| `apps/camera/help/zh.html` | help | modified | changed QC | 30219c26 |
| `apps/camera/index.html` | generated page | modified | changed QC | e4c82442 |
| `apps/camera/lang/ja.json` | strings | modified | changed QC | 30219c26 |
| `apps/camera/lang/th.json` | strings | modified | changed QC | 30219c26 |
| `apps/camera/lang/zh.json` | strings | modified | changed QC | 30219c26 |
| `apps/camera/style.css` | long names wrap | modified | agent-browser worst case 360px | e4c82442 |
| `docs/CHANGELOG.md` | generated | modified | changed QC | 30219c26 |
| `docs/HUB_API.md` | generated | modified | changed QC | 30219c26 |
| `docs/changelog/entries/2026-12-23-camera-keep-on.md` | entry | added | changed QC | uncommitted |
| `docs/systems/app-camera.md` | generated | modified | changed QC | 30219c26 |
| `docs/systems/hub-media.md` | generated | modified | changed QC | 30219c26 |
| `docs/systems/qc.md` | generated | modified | changed QC | 30219c26 |
| `main_python/api_index.json` | generated | modified | changed QC | 30219c26 |
| `main_python/cam_caps.py` | keep same-name cameras | modified | check_camera_keep | 30219c26 |
| `main_python/hub_api_cameras.py` | keeper, live and use-old routes | modified | check_camera_keep; not run on hardware | 30219c26 |
| `main_python/hub_auth.py` | login gate for new routes | modified | changed QC | 30219c26 |
| `main_python/main.py` | start keeper | modified | not run on hardware | 30219c26 |
| `qc/checks/check_camera_keep.py` | new check | added | pass | 30219c26 |
| `qc/checks/check_camera_standalone.py` | first listing timeout 5s -> 20s (main takes the same 2.6s; failed only under parallel load) | modified | run_qc --changed | uncommitted |

## Facts found
- The running hub uses the main checkout; after merge it needs a pull and restart.

## Done
- agent-browser + break-ui worst case at 360px: fixed use-old ReferenceError and long-name overflow.
- Changed QC 2508 passed, 0 failed (2026-12-23).

## Next
1. PR, CI, merge, then update the PC's hub.

## Blocked
- nothing
