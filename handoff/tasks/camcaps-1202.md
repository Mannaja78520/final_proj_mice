# Camera capabilities: use every camera to its best

Owner: claude:camcaps-1202 (cloud thread "Get the most from each camera for face reg")
Updated: 2026-12-02 14:17
Branch: claude/project-thread-db4sdd   Worktree: E:/final_proj/mice/wt_camcaps (never switch branches in E:/final_proj/mice/mice_system)
Last commit: b420ae6e
Plan: A64-1 (system)
User order 2026-12-02: capability-driven (use a feature when the camera has it, skip silently when not, never break other cameras),
config in config/*.json, OOP, max performance, save Claude tokens. Codex + Gemini do the coding; Claude reviews.
Any AI at its limit: its part moves to another AI from this file, no asking.

## Doing now
Claude: BRIO real features done on the real camera (FOV via XU, IR lit frames, face_stream job, IDs of 2 registered people OK). Waiting for the QC lock (queued: check_cam_ir, XU sabotage). Gemini job F (liveness: main_python/cam_liveness.py, config/liveness.json, check_cam_liveness) running, log .local/geminiF.log. Then: Help for liveness, docs, full QC (after #315), draft PR, label auto-merge.
Gemini job F (IR + colour liveness): DONE (pushed on `claude/project-thread-db4sdd`; simulated fakes only, no hardware spoof test yet).

## Split
- A (Codex gpt-6.2-sol medium): main_python/cam_caps.py (CamCaps probe class, cache by device name + USB id; parses
  `ffmpeg -list_options` output), config/camera_profiles.json (per-job mode preference), hub pcCamera mode choice in
  main_python/cam_relay.py + config/faces.json (-video_size/-framerate/-vcodec from chosen mode; no feature = today's command),
  QC check qc/checks/check_cam_caps.py with fake ffmpeg outputs (BRIO-like, laptop-like, cheap-cam-like) proven by sabotage,
  changelog entry. Files owned: those only.
- B (Gemini 4 Neon): (1) main_python/cam_ir.py: IR/MediaFrame reader class (winrt: MediaFrameSourceGroup, SourceKind Infrared),
  optional, silent when winrt missing; (2) main_python/photo_mode.py: offline photographer-image mode (tiled + multi-scale detect,
  max accuracy, not real-time, opt-in; reuse apps/faces detector wrappers, do not build a second router);
  (3) config/app_modes.json + main_python/app_modes.py registry (per app: realtime vs offline-quality modes);
  (4) later, after A lands: Help pages th/en/zh/ja in main_python/web/help/parts/ for the user-visible bits, then tools/build_web.py.
- Claude: Step 3 measurement (BRIO needs to be plugged in), docs/experiments/2026-12-02_camera_caps.md, review, QC, PR.

## Facts found (step 1, raw in .local/cam_probe/2026-12-02/)
- Attached now: laptop "FHD Camera" (USB 5986:1193): yuyv422+nv12 only (no mjpeg), 1920x1080@30, 1280x720@30, 960x540, 848x480 (15-30), 640x480, 640x360.
  UVC: no zoom/pan/tilt/focus; has exposure, backlight, WB, brightness, contrast, sharpness.
- IR "FHD IR Camera" not visible to ffmpeg dshow; readable by winrt MediaFrameSourceGroup (SourceKind=2 Infrared, 1 profile; also in group Rts-DMFT-Group).
- BRIO NOT attached. No Logitech software installed.
- Friend: browser getUserMedia 1280x720 ideal@30 (frontend/src/pages/CameraNode.tsx:115-117); det_size (320,320) engine.py:161,174,205,243;
  resize_for_detection max_side 960 engine.py:561. Our hub: config/faces.json pcCamera = dshow default size, scale=640:-2,fps=10.
- NUC thread (branch claude/project-thread-cf5kru): config/face_openvino.json "detSize", apps/faces/ov_session.py: reuse, do not duplicate.
- Timing lock: plan.py RUNNING AND file .local/perf/BENCH_LOCK (held 2026-12-02 by codex llm-runtimes-intel-1202).

## Sessions
- 2026-12-02 12:36 job A: Codex hit its usage limit (retry 4:45 PM) after only claim commits; job A handed to Gemini 4 Neon, session 'camcaps: cam_caps.py', log .local/geminiA.log (user order via coordinator, cmsg_01R7BbYxaTb3Yv9YS3gQaaA32VZjC8NqHLW1PzuAN6RD76).
- job B: Gemini 4 Neon, session 'camcaps: IR + photo mode + app modes', log .local/geminiB2.log.
Codex A: codex:12021226-5883. Gemini B: gemini:camcaps-1202 (camcaps: IR + photo mode + app modes). Claude retains task ownership and integration.

## Done

### Codex job A
Read handoff, claimed job A, and traced relay, packaging, and QC. Baseline cb2af438. Plan A64-1 (system).

### Gemini job A
Step 1: wrote config/camera_profiles.json and main_python/cam_caps.py (CameraMode, CameraDevice, CapturePlan, DShowParser, ProfileCatalog, CamCaps).
Step 2: wired CamCaps into main_python/cam_relay.py (parse_devices with USB id, build_pc_run, PcCamRelay) and config/faces.json (probe, profileJob, {mode_args}, preview scale=640:-2,fps=10 kept).
Step 3: wrote qc/checks/check_cam_caps.py (BRIO/laptop/cheap fakes, cache, fallback, relay, data-driven check); check_cam_caps + check_no_console_window + check_serve_stale passed (52/52); sabotage.py caught 4/4.
Step 4: registered cam_caps.py + camera_profiles.json in docs/systems.json, rebuilt docs/systems/ and docs/CHANGELOG.md, added 2026-12-02-camera-capabilities.md; check_cam_caps + check_pc_camera + check_no_console_window + check_serve_stale passed (simulated; no real hardware/BRIO tested). Note: check_systems flagged only untracked tools/codex_dispatch.py (outside job A).

### Gemini job B
Wrote items (1)-(3): main_python/cam_ir.py, config/photo_mode.json + main_python/photo_mode.py, config/app_modes.json + main_python/app_modes.py, QC checks (check_cam_ir, check_photo_mode, check_app_modes), docs/systems.json entries (hub-media, app-faces, hub-apps), and changelog entry 2026-12-02-ir-photo-app-modes.md. Shell denied: tests/builds/git left for Claude.

### Gemini job C
Step 1: added overlap=0.9 ValueError guard test in `qc/checks/check_photo_mode.py` and mixed-backend kind 1+2 IR-only filter test in `qc/checks/check_cam_ir.py`; both proven caught via `tools/sabotage.py` (1/1 each, restored green).
Step 2: added plain-language Help box (`#hub-camera-modes`) in `main_python/web/help/parts/hub.html` (th) + translations in `shared/web/lang/help/{en,zh,ja}.json`, rebuilt `main_python/web/help.html` via `tools/build_web.py`; `check_designer_first` + `check_build_web` + `check_help_drift` + `check_help_links` + `check_app_help` + `check_language` + `check_handoff_first` + `check_photo_mode` + `check_cam_ir` (467/467) and browser `check_help_topics` + `check_help_groups` (30/30) passed.

- 2026-12-02 13:20 job C: Gemini 4 Neon 'camcaps: checks fix + Help' (.local/geminiC.log): fix 2 silent QC checks + Help th/en/zh/ja.
- job D: Gemini 4 Neon 'camcaps: face stream + UVC' (.local/geminiD.log): cam_uvc.py + two-output face stream.
  Step 1 done: config/camera_profiles.json (uvcControls, uvcFlags, uvcLabStubs.logitech_brio_fov) + main_python/cam_uvc.py (UvcControls) + qc/checks/check_cam_uvc.py (pass + sabotage 4/4, simulated).
  Step 2 done: DualOutputBuilder (cam_caps.py), FaceStreamChannel + UvcControls hook (cam_relay.py), ?stream= routing (cam_sources.py, main.py), opt-in faceStream default off (config/faces.json, apps/faces/look.py, service.py), extended check_cam_caps (pass + sabotage 5/5, simulated).
  Step 3 done: registered cam_uvc.py in docs/systems.json, rebuilt docs/systems/ + docs/CHANGELOG.md (2026-12-02-cam-uvc-face-stream.md); QC check_cam_caps + check_cam_uvc + check_pc_camera + check_changelog + check_handoff_first + check_no_console_window passed (simulated; no real hardware/BRIO tested).
- job F (Gemini 4 Neon, .local/geminiF.log): `config/liveness.json` (all apps default `off`, all thresholds/N/tolerance in data), `main_python/cam_liveness.py` (`LivenessChecker`, `LivenessResult`, per-camera affine auto-calibration cached in `.local/cam_liveness/<key>.json`, re-learn on camera/res change, IR skin cues, embedding stub off, never raises), `qc/checks/check_cam_liveness.py` (44/44 pass + `sabotage.py` 6/6 caught, simulated fakes only), registered in `docs/systems.json` (`app-faces`) + rebuilt `docs/systems/app-faces.md` & `docs/CHANGELOG.md` (`2026-12-02-cam-liveness.md`). `check_handoff_first` pass; `check_systems`/`check_changelog` had only 2 unrelated other-AI flags (`tools/cam_mode_bench.py`, `2026-12-02-brio-desk.md`).

## Next
- Gemini job G 'camcaps: lab runner' (user 2026-12-02: finish everything except the real-camera lab test, which is tomorrow; starts after job F exits): new tools/cam_lab.py + config/cam_lab.json (all lists in config): guided lab runner for non-engineers, Thai prompts (th/en). `python tools/cam_lab.py` asks session name; per person (registered or not) and per distance in config [1,2,3,4,5,6,8,10,12,15] m says 'ไปยืนที่ X เมตร หันหน้าเข้ากล้อง แล้วกด Enter', waits for a face (timeout, skip allowed), captures per config mode list (BRIO 1080p30, 4K30 with 2x2 ROI, FOV 65/78/90 via cam_uvc XU; skip modes the camera lacks), runs detect + identify via existing modules (OvSession per-PC verdict, detSize from config/face_openvino.json, Face_Regonize gallery READ-ONLY), records face px, detected, top match + score + margin, latency; then 'ย้ายจุดถัดไปได้'. Then spoof section (phone photo, printout, real face at 0.5-1 m, liveness on via cam_liveness, IR when present) and lighting section (normal / backlight / dim at 2 m, backlight comp + exposure on/off). Saves raw JSON + markdown summary table + chart PNG under .local/cam_lab/<session>/ (never commit images or names; public docs use person A/B). Resume-able. QC check with fakes (fake camera frames + fake gallery), proven by sabotage. Then the rest of open items here: 2 silent XU sabotage cases, check_cam_liveness + sabotage, Help in 4 languages for liveness + lab runner, ONE full QC at the end, draft PR (body starts with the two attribution lines from the earlier task), mark ready + label auto-merge when full QC passes.
- Job G additions (user 2026-12-02: tomorrow in the lab press one button and testing starts at once, no 2-3 h setup): (a) generic launcher tools/lab_menu.py + config/lab_tests.json (each test = id, names th/en, command, needs[]; adding a test = one config entry); camera lab runner is the first entry; other threads add theirs later. (b) Desktop shortcut 'MICE Lab Test' plus launcher .bat in main_python/launchers that opens the menu; created by a small installer step entry in config/install_optional.json-style data, not by editing install.ps1. (c) Pre-flight inside cam_lab: BRIO present, packages importable, models present, Face_Regonize gallery reachable; anything missing is fixed automatically or shown in plain Thai with the fix, never a stack trace. (d) Tonight: install everything on this PC, pre-download/warm models, DRY-RUN the whole lab flow end to end with --replay using the BRIO bursts already captured in .local (fake prompts auto-answered), plus one live run with the BRIO at the desk without a person (expect skips, no crash); write the dry-run result into this task file. Merge with auto-merge after ONE full QC, then pull main on the PC and rebuild what CLAUDE.md says needs rebuilding, so tomorrow needs nothing.
Claude: run `python tools/systems.py build`, `python tools/changelog.py build`, `python qc/run_qc.py --quiet check_cam_ir check_photo_mode check_app_modes check_systems check_changelog check_handoff_first`.
Gemini job A: write camera_profiles.json + cam_caps.py, wire cam_relay.py + faces.json, add check_cam_caps.py + sabotage proof, register systems + changelog.
Review A and B diffs; step 3 once BRIO plugged in and lock free; quick QC, full QC once, PR ready + label auto-merge.

## Installer needs (for the installer thread; camera extras, all Windows-only, every item optional, skip silently when missing)
- pip: `comtypes`, `pygrabber` (DirectShow UVC controls + BRIO extension unit in main_python/cam_uvc.py, cam_xu.py)
- pip: `winrt-runtime`, `winrt-Windows.Foundation`, `winrt-Windows.Foundation.Collections`, `winrt-Windows.Devices.Enumeration`,
  `winrt-Windows.Media.Capture`, `winrt-Windows.Media.Capture.Frames`, `winrt-Windows.Storage.Streams`, `winrt-Windows.Graphics.Imaging`
  (IR camera in main_python/cam_ir.py; `Graphics.Imaging` was the missing one: without it IR frames opened but could not be read, measured 2026-12-02)
- imports to verify: `comtypes`, `pygrabber.dshow_graph`, `winrt.windows.media.capture.frames`, `winrt.windows.graphics.imaging`
- winget: nothing. The BRIO FOV works over the extension unit with no Logitech software (verified on a real BRIO 2026-12-02).
- group id suggestion for config/install_optional.json: `camera-extras`, windowsOnly true, each pip item installed alone, warn only on failure.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/camcaps-1202.md | Job E claim + deduplicated table | done | check_handoff_first pending | this checkpoint |
| main_python/cam_caps.py | Job A+D CamCaps + DualOutputBuilder | done | check_cam_caps + sabotage 5/5 (simulated) | da0905bc |
| main_python/cam_relay.py | Job A+D PcCamRelay dual-output + UVC apply | done | check_cam_caps + check_pc_camera + sabotage 5/5 (simulated) | da0905bc |
| main_python/cam_uvc.py | Job D DirectShow UvcControls class | done | check_cam_uvc + sabotage 4/4 (simulated) | 8244bcc4 |
| main_python/cam_sources.py | Job D stream param routing for pc: face stream | done | check_cam_caps + check_pc_camera (simulated) | da0905bc |
| main_python/main.py | Job D pass ?stream= on cam.stream and cam.jpg | done | check_pc_camera (simulated) | da0905bc |
| config/camera_profiles.json | Job A+D capability profiles + UVC table + BRIO XU stub | done | check_cam_uvc + check_cam_caps (simulated) | 8244bcc4 |
| config/faces.json | Job A+D pcCamera probe/profileJob/faceStream (off) | done | check_cam_caps (simulated) | da0905bc |
| apps/faces/look.py | Job D opt-in face stream URL for pc: cameras | done | check_cam_caps + sabotage 5/5 (simulated) | da0905bc |
| apps/faces/service.py | Job D wire face_stream opt-in to Looker/sync | done | check_cam_caps (simulated) | da0905bc |
| qc/checks/check_cam_caps.py | Job A+D fake camera + two-output + UVC tests | done | pass + sabotage 5/5 (simulated) | da0905bc |
| qc/checks/check_cam_uvc.py | Job D fake DirectShow UvcControls QC check | done | pass + sabotage 4/4 (simulated) | 8244bcc4 |
| main_python/cam_ir.py | Job B (1) WinRT IR reader | done | check_cam_ir (simulated) | f02efe6f |
| config/photo_mode.json | Job B (2) photo mode config | done | check_photo_mode (simulated) | f02efe6f |
| main_python/photo_mode.py | Job B (2) offline tiled detector | done | check_photo_mode (simulated) | f02efe6f |
| config/app_modes.json | Job B (3) per-app mode data | done | check_app_modes (simulated) | f02efe6f |
| main_python/app_modes.py | Job B (3) app mode registry | done | check_app_modes (simulated) | f02efe6f |
| qc/checks/check_cam_ir.py | Job B+C IR QC check + kind 1+2 filter | done | sabotage 1/1 caught + green (simulated) | f02efe6f |
| qc/checks/check_photo_mode.py | Job B+C photo mode QC + overlap guard | done | sabotage 1/1 caught + green (simulated) | f02efe6f |
| qc/checks/check_app_modes.py | Job B (3) app modes QC check | done | not run | f02efe6f |
| main_python/web/help/parts/hub.html | Job C Help parity `#hub-camera-modes` (th) | done | designer_first + help checks + browser | 67645f61 |
| shared/web/lang/help/en.json | Job C English Help translations (6 keys) | done | check_language + help checks | 67645f61 |
| shared/web/lang/help/zh.json | Job C Chinese Help translations (6 keys) | done | check_language + help checks | 67645f61 |
| shared/web/lang/help/ja.json | Job C Japanese Help translations (6 keys) | done | check_language + help checks | 67645f61 |
| main_python/web/help.html | Job C rebuilt via tools/build_web.py | done | check_build_web + designer_first | 67645f61 |
| docs/systems.json | Job A+B+D+E+F registered cam_liveness + liveness.json in app-faces | done | systems.py build ok; job F files owned (unrelated: tools/cam_mode_bench.py) | this checkpoint |
| docs/systems/app-faces.md | Job E+F rebuilt subsystem header | done | systems.py build ok | this checkpoint |
| docs/CHANGELOG.md | Job E+F rebuilt changelog | done | changelog.py build ok (unrelated: 2026-12-02-brio-desk.md) | this checkpoint |
| config/cam_range_sim.json | Job E camera/det/tiling/distance sim config | done | check_ref pass; check_cam_range_sim running | this checkpoint |
| tools/cam_range_sim.py | Job E OOP face range simulator (reuses OVSession) | done | 2-photo OV smoke pass (ov:GPU.0+ov:NPU); check_cam_range_sim running | this checkpoint |
| docs/ref_data.js | Job E add pinhole face_px formula + source | done | check_ref pass (441/441) | this checkpoint |
| docs/experiments/2026-12-02_camera_caps.md | Job E Simulated range method + numbers | pending | not run | uncommitted |
| qc/checks/check_cam_range_sim.py | Job E fake-detector QC check + sabotage | done | check_cam_range_sim running | this checkpoint |
| docs/changelog/entries/2026-12-02-cam-range-sim.md | Job E changelog entry | pending | not run | uncommitted |
| config/liveness.json | Job F IR+RGB liveness config (all apps default off, thresholds) | done | check_cam_liveness 44/44 + sabotage 6/6 (simulated) | 0cedf4b9 |
| main_python/cam_liveness.py | Job F LivenessChecker OOP module | done | check_cam_liveness 44/44 + sabotage 6/6 (simulated) | 0cedf4b9 |
| qc/checks/check_cam_liveness.py | Job F fake-only liveness QC check + sabotage | done | 44/44 pass + sabotage 6/6 caught (simulated) | bef00dc0 |
| docs/changelog/entries/2026-12-02-cam-liveness.md | Job F changelog entry | done | changelog.py build ok; valid entry | this checkpoint |
