# Camera capabilities (2026-12-02)

Goal: use each camera to its best, capability-driven (feature used when present, skipped silently when absent).
Raw probe output (private): `.local/cam_probe/2026-12-02/`. Task file: `handoff/tasks/camcaps-1202.md`.

## Probe results (laptop, tested against the real device)
- "FHD Camera" (USB 5986:1193): yuyv422 + nv12 only (no mjpeg). 1920x1080@30, 1280x720@30, 960x540 and 848x480 (15-30), 640x480@30, 640x360@30.
- UVC controls: no zoom / pan / tilt / focus. Exposure, backlight, white balance, brightness, contrast, sharpness present.
- IR "FHD IR Camera": not visible to ffmpeg dshow. Readable through Windows MediaFrameSourceGroup (SourceKind Infrared, 1 profile).
- BRIO: not attached on 2026-12-02. No Logitech software installed.
- Friend app: browser getUserMedia 1280x720 ideal @30 (`Face_Regonize/frontend/src/pages/CameraNode.tsx:115-117`), det_size (320,320) (`backend/app/face_recognition/engine.py:161,174,205,243`), `resize_for_detection` max side 960 (`engine.py:561`).
- Our hub before this work: dshow default size, `scale=640:-2,fps=10` for every camera (`config/faces.json` pcCamera).

## Measurements still to do (laptop, when `.local/perf/BENCH_LOCK` and plan.py RUNNING are free)
Not run yet. Fill in:
| Mode | Delivered fps | Hub CPU % |
|---|---|---|
| 640x480 yuyv | | |
| 1280x720 yuyv / nv12 | | |
| 1920x1080 yuyv / nv12 | | |

Simulated range: downscale real test face photos (`_photo_test`, git-ignored) to the pixel size a face has at distance d for FOV and resolution; formula goes in `docs/ref_data.js`. Detect at 320 / 480 / 640 and with 2x2 ROI tiles on a synthetic 4K frame. Report the largest d detected and correctly identified, plus p50 / p95 face-path latency with all apps running.

## BRIO lab checks (fill in numbers at the bench)
1. Plug in the BRIO. Run `ffmpeg -hide_banner -f dshow -list_options true -i video="Logitech BRIO"`. Expect mjpeg 3840x2160@30, 1920x1080@60, 1280x720@90; yuyv lower. Record actual list.
2. `ffmpeg -f dshow -video_size 3840x2160 -framerate 30 -vcodec mjpeg -i video="Logitech BRIO" -t 5 -f null -` for 4K30, 1080p60, 720p90. Record delivered fps and hub CPU %. Expect fps within 5% of the request.
3. Hub log shows the mode chosen by CamCaps for realtime_face. Expect the highest resolution whose fps >= target and whose decode cost fits.
4. UVC read-back: zoom, backlight, exposure applied and read back equal to the request (logged). A control the BRIO lacks is skipped without error.
5. FOV 65 / 78 / 90: Logitech extension-unit control, not zoom. Check whether Logi Tune / G HUB is needed; zoom-min is the wide fallback. Record which works.
6. IR stream (BRIO IR for Windows Hello): list with the IR reader class; record whether an app can read frames.
7. ROI tiling at 4K with a person at 1 m, 2 m, 3 m, 4 m: largest distance still detected and correctly identified. Compare with the simulated range above.
8. Other cameras still work unchanged (laptop FHD, a cheap 640x480 cam): same command as before this work.

## Laptop FHD Camera delivered fps (measured 2026-12-02 14:09, `tools/cam_mode_bench.py`, tested on the real device)
- Every listed mode (1920x1080, 1280x720, 960x540, 848x480, 640x480, 640x360; yuyv422 and nv12) delivered 15.1 fps although 30 was asked. ffmpeg CPU 0.0-0.4 % of all cores. Raw: `.local/cam_probe/2026-12-02/mode_bench.json`.
- Cause (OpenCV test at 1280x720): auto exposure in the room light caps the camera at about 15 fps. Default 14.9 fps. Manual exposure -7 gave 28.9 fps (darker image).
- Meaning for the profile: on a camera whose frame rate falls with auto exposure, the real-time face job can get double the rate by fixing a short exposure (or more light). This is why exposure, backlight and gain are capability entries in `config/camera_profiles.json`. Whether a short exposure still detects faces is part of the range simulation below.
