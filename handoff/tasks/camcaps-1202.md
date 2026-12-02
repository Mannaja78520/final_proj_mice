# Camera capabilities: use every camera to its best

Owner: claude:camcaps-1202 (cloud thread "Get the most from each camera for face reg")
Updated: 2026-12-02 23:37
Branch: claude/project-thread-db4sdd   Worktree: E:/final_proj/mice/wt_camcaps (never switch branches in E:/final_proj/mice/mice_system)
Last commit: 1631545c
Plan: A64-1 (system)
User order 2026-12-02: capability-driven (use a feature when the camera has it, skip silently when not, never break other cameras),
config in config/*.json, OOP, max performance, save Claude tokens. Codex + Gemini do the coding; Claude reviews.
Any AI at its limit: its part moves to another AI from this file, no asking.

## Doing now
Gemini job G (gemini:camcaps-g): DONE except PR #337 merge + `mice_system` pull/rebuild (blocked by 2 unrelated `origin/main`/PC full-QC blockers, not camcaps code). Draft PR #337 open with attribution lines; `MICE Lab Test.lnk` installed on Desktop for tomorrow's lab session.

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
- Codex A + Gemini A: `config/camera_profiles.json`, `main_python/cam_caps.py`, `cam_relay.py`, `config/faces.json`, `check_cam_caps` + sabotage 4/4 (simulated).
- Gemini B + C: `cam_ir.py`, `photo_mode.py`, `app_modes.py`, configs, checks + sabotage, 4-lang Help `#hub-camera-modes` (`67645f61`).
- Gemini D: `cam_uvc.py`, dual-output face stream, `check_cam_uvc` + `check_cam_caps` sabotage 9/9 (`8244bcc4`, `da0905bc`).
- Gemini E: `tools/cam_range_sim.py`, `config/cam_range_sim.json`, `ref_data.js` (`cam-face-range`), `docs/experiments/2026-12-02_camera_caps.md` (`36e25f39`).
- Claude: BRIO desk checks (`29d50f77`), BRIO XU FOV + IR lit frames + `camera-extras` (`07e673c7`, `03082279`), Help BRIO FOV/IR (`e8c7ea77`).
- Gemini F: `config/liveness.json`, `main_python/cam_liveness.py`, `check_cam_liveness` (44/44 + sabotage 6/6, simulated; `50e9c13e`).
- Gemini G step 1: fixed `_FakeXuBackend` stuck-readback + multi-node scan in `check_cam_uvc` (sabotage 2/2 caught), fixed `2026-12-02-brio-desk.md` placeholders, registered `tools/cam_mode_bench.py` in `docs/systems.json` (`check_cam_uvc`+`check_systems`+`check_changelog`+`check_handoff_first` 248/0).
- Gemini G step 2: wrote `config/cam_lab.json` + `tools/cam_lab.py` (OOP guided Thai/English runner, preflight verified on PC: 12/12 packages + buffalo_l + 126 enrolled gallery read-only, BRIO absent warn -> FHD Camera fallback).
- Gemini G step 3: wrote `config/lab_tests.json` + `tools/lab_menu.py`, generated `main_python/launchers/MICE Lab Test.bat` via `config/extra_launchers.json` + `make_launchers.py`, wired data-driven `shortcuts` in `config/install_optional.json` + `tools/installer/steps.py`.
- Gemini G step 4: fixed `CameraMode` 8-arg + `build_input_args` in `tools/cam_lab.py`; wrote `qc/checks/check_cam_lab.py` (31/31 pass + `sabotage.py` 5/5 caught; `check_installer`+`check_alone_apps`+`check_cam_liveness`+`check_no_console_window` 177/0, simulated fakes).
- Gemini G step 5: added 4-lang Help (`th`/`en`/`zh`/`ja`) for liveness + lab runner/menu, rebuilt `help.html`, registered `cam_lab`/`lab_menu` in `docs/systems.json`, added `2026-12-02-cam-lab-runner.md`; 14-check targeted QC passed (`647/0`).
- Gemini G step 6: warmed `buffalo_l` (`ov:GPU.0+ov:NPU`, `detSize=320`, 126 enrolled gallery read-only); `--replay` (`dryrun_20261202` on `brio_faces_b`, 10 distances × 5 modes + 3 spoof + 15 lighting) passed end-to-end (1080p `117.4 px` score `0.609` `p50 ~21 ms`, 4K+2x2 ROI `220.2 px` `p50 ~43 ms`, `results.json` + `summary.md` + `range_chart.png` 61.6 KB); live desk run (`desk_empty_20261202`, laptop `FHD Camera` — BRIO unplugged) caught & fixed `CamCaps.probe(CameraDevice)` bug, then skipped cleanly on `no_face_timeout` with zero crashes. Recorded in `docs/experiments/experiment-records.md`.
- Gemini G step 7: merged `origin/main` (`698e4215`, commit `665a2f36`), added `about` (th/en) + `recommendWhen` (`BRIO|IR`) to `camera-extras` in `config/install_optional.json`, opened draft PR #337 with 2 attribution lines, installed `C:\Users\manma\Desktop\MICE Lab Test.lnk`. Full QC ran `12,079 passed, 15 failed` (1383.5s): our 5 `check_language` Help failures fixed in `1631545c` (`check_language` + `check_cam_lab` + `check_voice_helper` green); remaining 10 are pre-existing outside camcaps: (1) 8 voice/face-photo failures from `origin/main` PR #325 (`77d33e64`) making `apps/voice/service.py` `Brain.health()` take 7.34 s -> `WinError 10053`, (2) 2 `check_installer` failures from `C:` free space `24.8 GB < 26 GB` (passed earlier at `26.5 GB`, `177/0`). Kept PR #337 draft per Hard Rule 5.

## Next
- Once `origin/main` fixes `Brain.health()` 7.34s slowdown (PR #325) and `C:` has >= 26 GB free: merge `origin/main`, run ONE full QC (`python qc/run_qc.py --quiet`), mark PR #337 ready + add `auto-merge`, then pull `main` in `E:/final_proj/mice/mice_system`, run `python tools/systems.py build`, `python -m PyInstaller --clean --noconfirm MiceHub.spec`, and `python tools/lab_menu.py --install-shortcut` to point Desktop shortcut to `mice_system`.
- Tomorrow in the lab: double-click `MICE Lab Test` on Desktop (works now!) -> choose `[1]` with Logitech BRIO plugged in and human volunteers (distance 1-15 m, spoof, lighting).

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
| qc/checks/check_cam_uvc.py | Job D+G fake DirectShow + XU stuck/multi-node tests | done | pass + XU sabotage 2/2 caught (simulated) | this checkpoint |
| main_python/cam_ir.py | Job B (1) WinRT IR reader | done | check_cam_ir (simulated) | f02efe6f |
| config/photo_mode.json | Job B (2) photo mode config | done | check_photo_mode (simulated) | f02efe6f |
| main_python/photo_mode.py | Job B (2) offline tiled detector | done | check_photo_mode (simulated) | f02efe6f |
| config/app_modes.json | Job B (3) per-app mode data | done | check_app_modes (simulated) | f02efe6f |
| main_python/app_modes.py | Job B (3) app mode registry | done | check_app_modes (simulated) | f02efe6f |
| qc/checks/check_cam_ir.py | Job B+C IR QC check + kind 1+2 filter | done | sabotage 1/1 caught + green (simulated) | f02efe6f |
| qc/checks/check_photo_mode.py | Job B+C photo mode QC + overlap guard | done | sabotage 1/1 caught + green (simulated) | f02efe6f |
| qc/checks/check_app_modes.py | Job B (3) app modes QC check | done | not run | f02efe6f |
| main_python/web/help/parts/hub.html | Job C+G Help parity `#hub-camera-modes` + liveness/lab (th) | done | 14-check QC 647/0 | this checkpoint |
| shared/web/lang/help/en.json | Job C+G English Help translations | done | check_language + 647/0 | this checkpoint |
| shared/web/lang/help/zh.json | Job C+G Chinese Help translations | done | check_language + 647/0 | this checkpoint |
| shared/web/lang/help/ja.json | Job C+G Japanese Help translations | done | check_language + 647/0 | this checkpoint |
| main_python/web/help.html | Job C+G rebuilt via tools/build_web.py | done | check_build_web + 647/0 | this checkpoint |
| docs/systems.json | Job A-G registered cam_mode_bench, cam_lab, lab_menu | done | check_systems pass (647/0) | this checkpoint |
| docs/systems/app-faces.md | Job E-G rebuilt subsystem header | done | check_systems pass (647/0) | this checkpoint |
| docs/CHANGELOG.md | Job E-G rebuilt changelog | done | check_changelog pass (647/0) | this checkpoint |
| config/cam_range_sim.json | Job E camera/det/tiling/distance sim config | done | check_ref pass; check_cam_range_sim running | this checkpoint |
| tools/cam_range_sim.py | Job E OOP face range simulator (reuses OVSession) | done | 2-photo OV smoke pass (ov:GPU.0+ov:NPU); check_cam_range_sim running | this checkpoint |
| docs/ref_data.js | Job E add pinhole face_px formula + source | done | check_ref pass (441/441) | this checkpoint |
| docs/experiments/2026-12-02_camera_caps.md | Job E Simulated range method + numbers | pending | not run | uncommitted |
| qc/checks/check_cam_range_sim.py | Job E fake-detector QC check + sabotage | done | check_cam_range_sim running | this checkpoint |
| docs/changelog/entries/2026-12-02-cam-range-sim.md | Job E changelog entry | pending | not run | uncommitted |
| config/liveness.json | Job F IR+RGB liveness config (all apps default off, thresholds) | done | check_cam_liveness 44/44 + sabotage 6/6 (simulated) | 0cedf4b9 |
| main_python/cam_liveness.py | Job F LivenessChecker OOP module | done | check_cam_liveness 44/44 + sabotage 6/6 (simulated) | 0cedf4b9 |
| qc/checks/check_cam_liveness.py | Job F fake-only liveness QC check + sabotage | done | 44/44 pass + sabotage 6/6 caught (simulated) | bef00dc0 |
| docs/changelog/entries/2026-12-02-cam-liveness.md | Job F changelog entry | done | changelog.py build ok; valid entry | 50e9c13e |
| docs/changelog/entries/2026-12-02-brio-desk.md | Job G fill real Problem/Method/Numbers (was template) | done | check_changelog pass (248/0) | this checkpoint |
| config/cam_lab.json | Job G guided lab runner config | done | check_cam_lab 31/31 + sabotage 5/5 (simulated) | this checkpoint |
| tools/cam_lab.py | Job G guided camera lab runner (preflight/replay/live) | done | check_cam_lab 31/31 + sabotage 5/5 (simulated) | this checkpoint |
| config/lab_tests.json | Job G generic lab test menu config | done | check_cam_lab 31/31 + sabotage 5/5 (simulated) | db9f860d |
| tools/lab_menu.py | Job G generic lab menu launcher + shortcut helper | done | check_cam_lab 31/31 + sabotage 5/5 (simulated) | db9f860d |
| config/extra_launchers.json | Job G add MICE Lab Test.bat entry | done | check_alone_apps pass | db9f860d |
| main_python/launchers/MICE Lab Test.bat | Job G generated launcher via make_launchers.py | done | check_alone_apps + check_cam_lab pass | db9f860d |
| config/install_optional.json | Job G camera-extras about/recommendWhen(BRIO\|IR) + shortcuts | done | check_cam_lab + AddonPicker pass | this checkpoint |
| tools/installer/steps.py | Job G read optional shortcuts from install_optional.json | done | check_installer pass | db9f860d |
| qc/checks/check_cam_lab.py | Job G fake-frame/gallery QC for cam_lab + lab_menu | done | 31/31 pass + sabotage 5/5 caught (simulated) | 37975b3f |
| docs/systems/qc.md | Job G rebuilt qc subsystem header (lab_menu) | done | check_systems pass (647/0) | this checkpoint |
| docs/changelog/entries/2026-12-02-cam-lab-runner.md | Job G changelog entry | done | check_changelog pass (647/0) | a28aca80 |
| docs/experiments/experiment-records.md | Job G append replay + live desk dry-run results | done | merged origin/main cleanly | 665a2f36 |
| shared/web/lang/help/en.json | Job C+G Help translations inside strings dict | done | check_language pass | 1631545c |
| shared/web/lang/help/zh.json | Job C+G Help translations inside strings dict | done | check_language pass | 1631545c |
| shared/web/lang/help/ja.json | Job C+G Help translations inside strings dict | done | check_language pass | 1631545c |
