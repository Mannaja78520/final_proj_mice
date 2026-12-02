# Camera capabilities: use every camera to its best

Owner: claude:camcaps-1202 (cloud thread "Get the most from each camera for face reg")
Branch: claude/project-thread-db4sdd   Worktree: E:/final_proj/mice/wt_camcaps (never switch branches in E:/final_proj/mice/mice_system)
User order 2026-12-02: capability-driven (use a feature when the camera has it, skip silently when not, never break other cameras),
config in config/*.json, OOP, max performance, save Claude tokens. Codex + Gemini do the coding; Claude reviews.
Any AI at its limit: its part moves to another AI from this file, no asking.

## Doing now
Codex job A + Gemini job B dispatched (see Sessions). Claude waits and reviews.

### Codex job A
Implement job A in claimed paths, register new runtime files, generate changelog, and add simulated QC.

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
Codex A: codex:12021226-5883. Claude retains task ownership and integration.

## Done

### Codex job A
Read handoff, claimed job A, and traced relay, packaging, and QC. Baseline cb2af438. Plan A64-1 (system).

## Next
Codex job A: run focused QC and sabotage before handing the branch to Claude.
Review A and B diffs; step 3 once BRIO plugged in and lock free; quick QC, full QC once, PR ready + label auto-merge.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| handoff/tasks/camcaps-1202.md | Job A checkpoints | done | scope checked | this checkpoint |
| main_python/cam_caps.py | Job A | pending | not run | - |
| main_python/cam_relay.py | Job A | pending | not run | - |
| config/camera_profiles.json | Job A | pending | not run | - |
| config/faces.json | Job A | pending | not run | - |
| qc/checks/check_cam_caps.py | Job A | pending | not run | - |
| docs/systems.json | Job A registry or changelog | pending | not run | - |
| docs/systems/hub-media.md | Job A registry or changelog | pending | not run | - |
| docs/systems/README.md | Job A registry or changelog | pending | not run | - |
| docs/changelog/entries/2026-12-02-camera-capabilities.md | Job A registry or changelog | pending | not run | - |
| docs/CHANGELOG.md | Job A registry or changelog | pending | not run | - |
