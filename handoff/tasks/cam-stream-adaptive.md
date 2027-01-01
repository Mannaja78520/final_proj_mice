# Live view: suit slow devices (measure adaptive MJPEG and WebRTC, build the winner)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation:
Lease-until: 2027-01-01 17:48 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 17:03 +0700
Branch: claude/cam-webrtc-0101
Last commit: 253530d0
Plan: -

## Goal
Owner 2027-01-01, project chat: asked whether streaming can adapt like https://youtube.com/shorts/I4-sTwsWgp8 (the clip shows adaptive bitrate, not WebRTC), then "ทำเลย" for WebRTC from the central hub because some receiving devices are slow.

## Requirements and decisions
- 2027-01-01 owner: our apps stream through the hub; some receivers are slow.
- 2027-01-01 coordinator: measure MJPEG against WebRTC (latency, hub CPU, throttled weak client, bandwidth); keep a fallback to the current path; one shared implementation; no friend apps, no NUC; do not stop other threads' processes.

## Doing now
Harness outside the repo: made-up 720p30 frames, real cam_relay fan-out, headless Chrome clients with CPU and link limits. Compare current MJPEG, per-viewer adaptive MJPEG, aiortc WebRTC. Then build the winner in apps/camera/cam_stream.py, checked by a new QC case.
- apps/camera/cam_stream.py: fit=auto viewers get a smaller picture when sending is slow (qc/checks/check_cam_fit.py).
- apps/camera/app.js, apps/camera/watch.html, apps/voice/app.js: our live views ask for fit=auto (check_camera_web, check_voice_cam).
- apps/camera/help/th.html, apps/camera/help/en.html, apps/camera/help/ja.html, apps/camera/help/zh.html: one Help sentence (check_app_help).
- apps/camera/index.html, apps/voice/index.html, apps/voice/index.legacy.html: built by tools/build_web.py (check_build_web).
- qc/checks/check_voice_view.py: the expected live url now ends with &fit=auto (the check itself).
- docs/CHANGELOG.md, docs/changelog/entries/2027-01-01-cam-fit-screen.md, docs/experiments/experiment-records.md: records.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 3edf79f5

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/app.js` | - | modified | not run | 9f5a941d |
| `apps/camera/cam_stream.py` | - | modified | not run | 9f5a941d |
| `apps/camera/help/en.html` | - | modified | not run | 9f5a941d |
| `apps/camera/help/ja.html` | - | modified | not run | 9f5a941d |
| `apps/camera/help/th.html` | - | modified | not run | 9f5a941d |
| `apps/camera/help/zh.html` | - | modified | not run | 9f5a941d |
| `apps/camera/index.html` | - | modified | not run | 9f5a941d |
| `apps/camera/watch.html` | - | modified | not run | 9f5a941d |
| `apps/voice/app.js` | - | modified | not run | 64769e3f |
| `apps/voice/index.html` | - | modified | not run | 64769e3f |
| `apps/voice/index.legacy.html` | - | modified | not run | 64769e3f |
| `docs/CHANGELOG.md` | - | modified | not run | 9f5a941d |
| `docs/changelog/entries/2027-01-01-cam-fit-screen.md` | - | added | not run | 64769e3f |
| `docs/changelog/looks/cam-webrtc-0101.json` | - | added | not run | 253530d0 |
| `docs/experiments/experiment-records.md` | - | modified | not run | 9f5a941d |
| `docs/systems/app-camera.md` | - | modified | not run | 64769e3f |
| `docs/systems/hub-media.md` | - | modified | not run | 64769e3f |
| `docs/systems/motion-smooth.md` | - | modified | not run | 64769e3f |
| `docs/systems/qc.md` | - | modified | not run | 64769e3f |
| `qc/checks/check_cam_fit.py` | - | added | not run | 9f5a941d |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Tried
- Tried 2027-01-01 18:17:30 claude (normal): a code change - failed: still red: check_voice_view, check_one_app_per_pr
