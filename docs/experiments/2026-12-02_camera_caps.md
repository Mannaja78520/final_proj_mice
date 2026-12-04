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

## Simulated range (2026-12-02 14:46, `tools/cam_range_sim.py`, simulated — not real bench distance)

- **Formula** (`docs/ref_data.js` `cam-face-range`, `tools/cam_range_sim.py` `RangeFormula.face_px()`): `face_px = frame_width_px * face_width_m / (2 * d * tan(hFov / 2))` with `face_width_m = 0.15 m` (rectilinear pinhole lens, frontal face normal to axis). Config: `config/cam_range_sim.json`. Raw rows (50 configs, private): `.local/cam_probe/2026-12-02/range_sim.json`.
- **Method:** 10 real enrolled face photos sampled evenly from `Face_Regonize` (full 126-person gallery, zero APOE/Kittifirst records), downscaled to `face_px` (`cv2.INTER_AREA`) and pasted onto a synthetic neutral frame (`128 +/- 4` gray) at deterministic positions across distances `[1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0]` m. Ran the project's InsightFace `buffalo_l` (`det_10g` + `w600k_r50`) via reused `apps/faces/ov_session.py` (`OVSession`) using this PC's saved verdict (`ov:GPU.0` detect + `ov:NPU` embed), `config/face_openvino.json` `matchThreshold = 0.45` (default `detSize = 320`, plus opt-in `480 / 640 / 960`), tiling `off` vs `2x2` (20% overlap), low priority under `BENCH_LOCK` + `plan.py running`. Success criterion: `>= 80%` (`>= 8/10`) detected (IoU >= 0.3) and correctly identified against all 126 enrolled embeddings. Zero wrong-person matches across all 50 configs.

| Camera (W x H, hFOV) | detSize | Tiling | Max detected (m) | Max identified (m) | p50 (ms) | p95 (ms) |
|---|---|---|---:|---:|---:|---:|
| brio_4k_fov65 (3840x2160, 65 deg) | 320 | off / 2x2 | 2.5 / 6.0 | 2.5 / 6.0 | 8.2 / 41.7 | 21.5 / 56.0 |
| brio_4k_fov65 (3840x2160, 65 deg) | 480 | off / 2x2 | 5.0 / 10.0 | 5.0 / 10.0 | 26.7 / 68.8 | 29.2 / 82.9 |
| brio_4k_fov65 (3840x2160, 65 deg) | 640 | off / 2x2 | 6.0 / 15.0 | 6.0 / 15.0 | 36.0 / 109.9 | 38.3 / 125.9 |
| brio_4k_fov65 (3840x2160, 65 deg) | 960 | off / 2x2 | 10.0 / 15.0 | 10.0 / 15.0 | 72.5 / 250.8 | 76.7 / 278.1 |
| brio_4k_fov78 (3840x2160, 78 deg) | 320 | off / 2x2 | 2.0 / 5.0 | 2.0 / 5.0 | 8.2 / 41.5 | 20.9 / 54.4 |
| brio_4k_fov78 (3840x2160, 78 deg) | 480 | off / 2x2 | 3.0 / 8.0 | 3.0 / 8.0 | 25.8 / 68.8 | 29.1 / 83.0 |
| brio_4k_fov78 (3840x2160, 78 deg) | 640 | off / 2x2 | 6.0 / 12.0 | 6.0 / 12.0 | 35.9 / 110.4 | 38.7 / 124.2 |
| brio_4k_fov78 (3840x2160, 78 deg) | 960 | off / 2x2 | 10.0 / 15.0 | 10.0 / 15.0 | 71.4 / 244.0 | 86.6 / 276.7 |
| brio_4k_fov90 (3840x2160, 90 deg) | 320 | off / 2x2 | 1.5 / 3.0 | 1.5 / 3.0 | 8.1 / 36.2 | 20.6 / 54.4 |
| brio_4k_fov90 (3840x2160, 90 deg) | 480 | off / 2x2 | 2.5 / 6.0 | 2.5 / 6.0 | 16.1 / 68.4 | 28.0 / 82.5 |
| brio_4k_fov90 (3840x2160, 90 deg) | 640 | off / 2x2 | 5.0 / 10.0 | 5.0 / 10.0 | 35.3 / 109.4 | 38.4 / 122.5 |
| brio_4k_fov90 (3840x2160, 90 deg) | 960 | off / 2x2 | 6.0 / 15.0 | 6.0 / 15.0 | 70.3 / 246.2 | 73.5 / 295.7 |
| brio_1080p_fov78 (1920x1080, 78 deg) | 320 | off / 2x2 | 2.0 / 5.0 | 2.0 / 5.0 | 8.3 / 41.3 | 21.9 / 53.6 |
| brio_1080p_fov78 (1920x1080, 78 deg) | 480 | off / 2x2 | 3.0 / 8.0 | 3.0 / 8.0 | 25.8 / 69.5 | 27.8 / 82.7 |
| brio_1080p_fov78 (1920x1080, 78 deg) | 640 | off / 2x2 | 6.0 / 12.0 | 6.0 / 10.0 | 36.1 / 128.5 | 38.1 / 253.2 |
| brio_1080p_fov78 (1920x1080, 78 deg) | 960 | off / 2x2 | 10.0 / 15.0 | 10.0 / 12.0 | 69.7 / 241.2 | 73.5 / 269.8 |
| brio_720p_fov78 (1280x720, 78 deg) | 320 | off / 2x2 | 2.0 / 5.0 | 2.0 / 5.0 | 7.7 / 40.8 | 19.8 / 53.9 |
| brio_720p_fov78 (1280x720, 78 deg) | 480 | off / 2x2 | 3.0 / 8.0 | 3.0 / 8.0 | 25.9 / 68.7 | 29.3 / 82.1 |
| brio_720p_fov78 (1280x720, 78 deg) | 640 | off / 2x2 | 6.0 / 12.0 | 6.0 / 8.0 | 40.0 / 131.5 | 48.6 / 189.4 |
| brio_720p_fov78 (1280x720, 78 deg) | 960 | off / 2x2 | 10.0 / 15.0 | 8.0 / 8.0 | 70.3 / 263.9 | 78.3 / 315.1 |
| laptop_fhd_1080p_fov78 (1920x1080, 78 deg) | 320 | off / 2x2 | 2.0 / 5.0 | 2.0 / 5.0 | 8.6 / 41.1 | 20.6 / 54.0 |
| laptop_fhd_1080p_fov78 (1920x1080, 78 deg) | 480 | off / 2x2 | 3.0 / 8.0 | 3.0 / 8.0 | 25.6 / 69.1 | 28.3 / 83.2 |
| laptop_fhd_1080p_fov78 (1920x1080, 78 deg) | 640 | off / 2x2 | 6.0 / 12.0 | 6.0 / 10.0 | 43.8 / 143.2 | 51.5 / 165.9 |
| laptop_fhd_1080p_fov78 (1920x1080, 78 deg) | 960 | off / 2x2 | 10.0 / 15.0 | 10.0 / 12.0 | 74.8 / 239.6 | 91.5 / 265.0 |

- **Short exposure (0.5x brightness) check on `laptop_fhd_1080p_fov78` (`off`):** `detSize=320` held `2.0 m` detect/ID (`p50 10.5 / p95 24.5 ms`, 0 wrong); `detSize=640` held `6.0 m` detect/ID (`p50 42.9 / p95 51.9 ms`, 0 wrong) — darkening to 0.5x did not cut simulated range, supporting shorter manual exposure when room light caps fps.
- **Takeaways & limits:**
  1. At default `detSize = 320` without tiling, 4K / 1080p / 720p at 78 deg all cap at **2.0 m** (`p95 ~21 ms`) because `det_10g` resizes the full frame to 320 px before detection. Narrowing BRIO FOV (`90 -> 78 -> 65 deg`) raises `320 off` range `1.5 -> 2.0 -> 2.5 m` at zero latency cost.
  2. `detSize = 640, tiling = off` (`p50 ~36 ms / p95 ~38 ms`) beats `320 + 2x2` on BOTH range (**6.0 m** vs 5.0 m at 78 deg) AND latency (38 ms vs 54 ms p95).
  3. 4K pays off once `detSize >= 640` with `2x2` tiling (or `960`): at `640 + 2x2` (`p95 ~125 ms`), identification scales cleanly with sensor resolution — **8.0 m** (720p) -> **10.0 m** (1080p) -> **12.0 m** (4K 78 deg) -> **15.0 m** (4K 65 deg, sweep cap).
  4. **Simulated upper bound only:** neutral background, sharp downscaled portraits, no real lens distortion / motion blur / sensor noise / real multi-app GPU contention; verify with a live person at the bench once the BRIO is attached.

## BRIO desk checks (real Logitech BRIO, USB 046d:085e, 2026-12-02 16:00-16:15; raw `.local/cam_probe/2026-12-02/brio_*`)

- **Modes (ffmpeg dshow `-list_options`)**: mjpeg 4096x2160@30, 3840x2160@30, 2560x1440@30, 1920x1080@60, 1280x720@90, 640x480@120, plus 30 fps modes down to 160x120. yuyv422 and nv12 only reach 1920x1080@30 (no 4K). Raw: `brio_list_options.txt`.
- **Plan check (`CamCaps.plan` on the real text)**: `realtime_face_60` -> 1920x1080 mjpeg @60 (ffmpeg arg `60`), `realtime_face_90` -> 1280x720 mjpeg @90, `preview` -> 1280x720 mjpeg. **Bug found and fixed:** `realtime_face` picked 4096x2160 (more pixels than 3840x2160, but DCI 4K, not 16:9). Fix: `maxWidth: 3840` in `config/camera_profiles.json`. The fake BRIO fixture had no 4096 mode, so QC missed it.
- **Delivered fps and `ffmpeg` CPU (`tools/cam_mode_bench.py`, 5 s per mode, `-f null`)**: 4K mjpeg 27.9 fps / 3.1 % of all cores; 2560x1440 mjpeg 30.0 / 2.2 %; 1080p mjpeg 60.1 / 2.6 %; 1080p yuyv422 29.8 / 0.4 %; 720p yuyv422 30.0 / 0.4 %. 720p90 mjpeg could not be benched with the raw fps `90.0001` (dshow refuses it), but `-framerate 90` works; the plan already rounds. Bench now rounds the same way. Raw: `brio_mode_bench.json`.
- **UVC (`cam_uvc.UvcControls`, DirectShow, no Logitech software installed)**: reported and read back correctly: zoom 100-500 (default 100 = widest), pan/tilt -10..10, exposure -11..-2 (auto+manual), focus 0-255 step 5 (auto+manual), brightness/contrast/saturation/sharpness/gain 0-255, white balance 2000-7500 (auto+manual), backlight 0-1. Apply + read back verified for zoom (100/150/200), backlight (0/1), exposure (-9/-8/-4/-11, auto). Values stay after the stream closes. FOV 65/78/90 (Logitech XU) is not reachable through DirectShow zoom: stays a lab item.
- **IR**: the BRIO shows as a Windows MediaFrameSourceGroup `Logitech BRIO` (SourceKind 2 Infrared, 340x340), but `cam_ir` `grab_once` returned no frame in 3 tries (no IR image saved). Not usable by apps today; open lab item (try Windows Hello face-sign-in setup / another reader).
- **Real face burst (the user, close to the desk, 6 frames per mode; frames stay local, never committed; no identity check, the user is not enrolled)**: face found in all 6/6 frames in every mode and detSize 320/480/640. Face box width in the frame: 720p 138-140 px, 1080p30 226-249 px, 1080p60 207-214 px, 4K 356-376 px; detect score 0.73-0.90. Rough distance at a guessed 78 deg FOV and 15 cm face: 0.75-1.0 m. Latency here is per frame with CUDA onnxruntime (this run did not load the saved iGPU+NPU verdict): detSize 320/480/640 with no tiles 39-62 ms p50 (1280x720 had a few slow first-frame outliers up to 4.2 s p95), 4K no tiles 27-50 ms p50, 4K 2x2 tiles 86-116 ms p50 (p95 88-136 ms). Not measured with all apps running.
- **Capture-mode choice (NUC thread, PR #314, offline stills, 125 people)**: detect at 640 on the downscaled frame but take the aligned 112 px crop from a 1280x720 frame: correct-person at a 12 px face (in the 640 frame) 0.8 % -> 66 %, 16 px 16 % -> 86 %, 20 px 46 % -> 94 %; cost +13 KB/frame (1.5 vs 0.4 Mbps at 10 fps MJPEG q6), +3.4 ms decode; 1920 adds only 0-3 points for 2.4x the bytes. So the opt-in face stream now uses the 720p30 `preview` job (comment in `config/faces.json`); 1080p/4K stay for ROI tiling of far faces (`realtime_face`).
- **Status:** BRIO parts of the QC checks are tested against fakes (the fixtures); the numbers above are real BRIO desk measurements. Not done: p50/p95 with all apps running, live distance sweep, FOV switching, IR frames.
