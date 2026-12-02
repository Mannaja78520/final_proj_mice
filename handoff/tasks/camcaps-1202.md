# Camera capabilities: use every camera to its best

Owner: claude:camcaps-1202 (cloud thread "Get the most from each camera for face reg")
Updated: 2026-12-02 12:49
Branch: claude/project-thread-db4sdd   Worktree: E:/final_proj/mice/wt_camcaps (never switch branches in E:/final_proj/mice/mice_system)
Last commit: 0947c348
Plan: A64-1 (system)
User order 2026-12-02: capability-driven (use a feature when the camera has it, skip silently when not, never break other cameras),
config in config/*.json, OOP, max performance, save Claude tokens. Codex + Gemini do the coding; Claude reviews.
Any AI at its limit: its part moves to another AI from this file, no asking.

## Doing now
Codex job A + Gemini job B dispatched (see Sessions). Claude waits and reviews.

### Gemini job A (camcaps: cam_caps.py)
Done (all steps complete, pushed to origin claude/project-thread-db4sdd; ready for Claude review + integration).

### Gemini job B
Items (1)-(3) written; waiting on Claude for build, QC, and git. Item (4) Help waits until job A lands.

### Gemini job D (camcaps: face stream + UVC)
Done (Steps 1-3 complete, sabotage verified, systems + changelog rebuilt, pushed to origin claude/project-thread-db4sdd).

### Gemini job C (camcaps: checks fix + Help)
Done (Step 1 sabotage checks caught + pushed; Step 2 th/en/zh/ja Help parity rebuilt and verified with designer_first + all help checks; pushed to origin claude/project-thread-db4sdd).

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

## Next
Claude: run `python tools/systems.py build`, `python tools/changelog.py build`, `python qc/run_qc.py --quiet check_cam_ir check_photo_mode check_app_modes check_systems check_changelog check_handoff_first`.
Gemini job A: write camera_profiles.json + cam_caps.py, wire cam_relay.py + faces.json, add check_cam_caps.py + sabotage proof, register systems + changelog.
Review A and B diffs; step 3 once BRIO plugged in and lock free; quick QC, full QC once, PR ready + label auto-merge.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/camcaps-1202.md | Job A checkpoints | done | scope checked | this checkpoint |
| main_python/cam_caps.py | Job A CamCaps probe/cache/plan classes | done | not run | 6c542c1a |
| main_python/cam_relay.py | Job A wired CamCaps into pc_devices/pc_relay | done | check_cam_caps + sabotage 4/4 (simulated) | 9b033063 |
| config/camera_profiles.json | Job A data-driven capability profiles | done | check_cam_caps + sabotage 4/4 (simulated) | 6c542c1a |
| config/faces.json | Job A added pcCamera probe/profileJob/{mode_args} | done | check_cam_caps (simulated) | 9b033063 |
| qc/checks/check_cam_caps.py | Job A 3-camera fake QC check | done | pass + sabotage 4/4 (simulated) | 0947c348 |
| docs/systems.json | Job A registered cam_caps.py + camera_profiles.json in hub-media (kept Job B entries) | done | systems.py build ok (check_systems only flags unrelated tools/codex_dispatch.py) | this checkpoint |
| docs/systems/hub-media.md | Job A rebuilt subsystem header | done | systems.py build ok | this checkpoint |
| docs/systems/README.md | Job A rebuilt systems index | done | systems.py build ok | this checkpoint |
| docs/changelog/entries/2026-12-02-camera-capabilities.md | Job A changelog entry | done | changelog.py build + check_changelog pending commit | this checkpoint |
| docs/CHANGELOG.md | Job A rebuilt changelog | done | changelog.py build ok | this checkpoint |
| main_python/cam_ir.py | Job B (1) WinRT IR reader | done | not run (shell denied) | uncommitted |
| config/photo_mode.json | Job B (2) photo mode config | done | not run (shell denied) | uncommitted |
| main_python/photo_mode.py | Job B (2) offline tiled detector | done | not run (shell denied) | uncommitted |
| config/app_modes.json | Job B (3) per-app mode data | done | not run (shell denied) | uncommitted |
| main_python/app_modes.py | Job B (3) app mode registry | done | not run (shell denied) | uncommitted |
| qc/checks/check_cam_ir.py | Job B (1) IR QC check | done | not run (shell denied) | uncommitted |
| qc/checks/check_photo_mode.py | Job B (2) photo mode QC check | done | not run (shell denied) | uncommitted |
| qc/checks/check_app_modes.py | Job B (3) app modes QC check | done | not run (shell denied) | uncommitted |
| docs/systems.json | Job B added hub-media/app-faces/hub-apps entries | done | not run (shell denied) | uncommitted |
| docs/changelog/entries/2026-12-02-ir-photo-app-modes.md | Job B changelog entry | done | not run (shell denied) | uncommitted |
| main_python/cam_uvc.py | Job D DirectShow UvcControls class | done | check_cam_uvc + sabotage 4/4 (simulated) | 8244bcc4 |
| config/camera_profiles.json | Job D UVC property table + BRIO XU lab stub | done | check_cam_uvc + check_cam_caps (simulated) | 8244bcc4 |
| main_python/cam_caps.py | Job D DualOutputBuilder two-output face stream | done | check_cam_caps + sabotage 5/5 (simulated) | da0905bc |
| main_python/cam_relay.py | Job D dual-output PcCamRelay + UvcControls apply | done | check_cam_caps + check_pc_camera + sabotage 5/5 (simulated) | da0905bc |
| main_python/cam_sources.py | Job D stream param routing for pc: face stream | done | check_cam_caps + check_pc_camera (simulated) | da0905bc |
| main_python/main.py | Job D pass ?stream= on cam.stream and cam.jpg | done | check_pc_camera (simulated) | da0905bc |
| config/faces.json | Job D opt-in pcCamera.faceStream (default off) | done | check_cam_caps (simulated) | da0905bc |
| apps/faces/look.py | Job D opt-in face stream URL for pc: cameras | done | check_cam_caps + sabotage 5/5 (simulated) | da0905bc |
| apps/faces/service.py | Job D wire face_stream opt-in to Looker/sync | done | check_cam_caps (simulated) | da0905bc |
| qc/checks/check_cam_uvc.py | Job D fake DirectShow UvcControls QC check | done | pass + sabotage 4/4 (simulated) | 8244bcc4 |
| qc/checks/check_cam_caps.py | Job D extended with two-output + look + UVC tests | done | pass + sabotage 5/5 (simulated) | da0905bc |
| docs/systems.json | Job D registered cam_uvc.py + UvcControls in hub-media | done | systems.py build ok | this checkpoint |
| docs/systems/hub-media.md | Job D rebuilt subsystem header | done | systems.py build ok | this checkpoint |
| docs/systems/README.md | Job D rebuilt systems index | done | systems.py build ok | this checkpoint |
| docs/changelog/entries/2026-12-02-cam-uvc-face-stream.md | Job D changelog entry | done | changelog.py check ok | this checkpoint |
| docs/CHANGELOG.md | Job D rebuilt changelog | done | changelog.py build ok | this checkpoint |
| qc/checks/check_photo_mode.py | Job C add overlap=0.9 ValueError guard test | done | sabotage 1/1 caught + green (simulated) | f02efe6f |
| qc/checks/check_cam_ir.py | Job C add fake-backend kind 1+2 filter test | done | sabotage 1/1 caught + green (simulated) | f02efe6f |
| main_python/web/help/parts/hub.html | Job C Help parity `#hub-camera-modes` (th, plain words, `.tech` config paths) | done | designer_first + help checks 467/467 + browser 30/30 | this checkpoint |
| shared/web/lang/help/en.json | Job C English Help translations (6 keys) | done | 4-lang key check + check_language + help checks | this checkpoint |
| shared/web/lang/help/zh.json | Job C Chinese Help translations (6 keys) | done | 4-lang key check + check_language + help checks | this checkpoint |
| shared/web/lang/help/ja.json | Job C Japanese Help translations (6 keys) | done | 4-lang key check + check_language + help checks | this checkpoint |
| main_python/web/help.html | Job C rebuilt via tools/build_web.py | done | check_build_web + designer_first + help checks | this checkpoint |
