# PC camera grey bars are painted over

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2026-12-27 02:48 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 02:03 +0700
Branch: claude/cam-grey-frames-1226
Last commit: -
Plan: -

## Goal
"แถบเทาที่มาเป็นช่วงๆนั้นมาทุกที่ทุกรอบ" (user 2026-12-26): no grey bars in the PC camera picture.

## Requirements and decisions
- Fix the grey bars and verify on the laptop FHD camera only, never a phone camera (user 2026-12-26, project thread).

## Doing now
Resumed 2026-12-27 on the same laptop: measured with the real camera, merged origin/main, preparing the PR for merge.

## File status
Baseline: ecbd0bda

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/cam_relay.py` | grey_lines + Mender fill passing grey bars from the last shown picture | done, not tried inside the Hub | check_camera_hub | e7ccb363 |
| `qc/checks/check_camera_hub.py` | checks for the mending | done | check_camera_hub | e7ccb363 |
| `docs/changelog/entries/2026-12-26-torn-frames.md` | entry | done | changelog build | e7ccb363 |
| `docs/CHANGELOG.md` | generated | done | changelog build | e7ccb363 |

## Facts found
- The bars are already in the frames from Windows' own Media Foundation capture (no Hub, no ffmpeg): 1080p 96/300 and 122/300, 720p 70/300, 640x480 13/300, 640x360 28/300 (smaller sizes not checked by eye).
- GPU-surface and CPU capture paths both have them; ffmpeg dshow yuyv422 and nv12 both have them. No software setting removed them. Camera/USB or Windows decoder: not separable without other hardware.
- Bar lines are exactly Y=U=V=128 in 8 px rows. A wider range (126..130) wrongly marks still wall rows.
- Not checked: Windows Camera app, phone camera bars, PC reboot (uptime since 2026-12-25 09:25).

- 2026-12-27, same laptop (boot 2026-12-25 09:25), FHD Camera by name: 1920x1080 180 s gave 5401 frames, 0 with bars, mender 3.2 ms per frame; 1280x720 30 s gave 900 frames, 0 bad, 1.6 ms. The fault is intermittent: it did not happen in this run, the cause is not proven. The mender stays as a safe fallback (no false marks).

## Done
- Mender written; 20 s recording: 80 bad pictures of 600 before, 1 after, 14.9 ms per picture (two streams are mended).

## Next
1. PR 743: merge, rebuild MiceHub.exe, look at the live view.
2. If bars come back, record a clip and check the mender inside the Hub.
3. Separate asks still open: face boxes scattered and lagging on the station, detection size by camera resolution, crowd mode (1280), tracking walking people. Face_Regonize PR 15 is a draft waiting for a real-camera test.

4. User asked 2026-12-26 about blur: virtual camera outputs 1280x720 (apps/camera/virtual_cam.py) and the station asks max 1280x720 (Face_Regonize CameraNode.tsx), camera gives 1920x1080. Try 1080p for both and measure sharpness and CPU. Not measured yet.

## Blocked
- nothing
