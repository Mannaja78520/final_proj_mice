# Lab day: every test that needs a board, the robot or a person

Owner:
Updated: 2026-10-23 03:28 (Bangkok)
Branch: main
Last commit: see git log
Plan: A47-13 (this list), and the ids on each line

## Goal
User 2026-10-22 20:19Z: "ทำทุกอย่างเท่าที่ทำได้ก่อนเลยนะไม่ต้องรอบอร์ดอย่างเดียวบอร์ดมาค่อยแก้ทีเดียว"
(do everything possible first; boards come later and get fixed in one go).
Everything that does not need a board is done or waits on the user/friend (see
"Not hardware" below). This file is the ONE checklist for the combined lab
session (lab until 21:00 Thai). Tick a line here and write the measurement into
the plan task it names. Detail for a line lives in the file it points to.

## Doing now
nothing - waiting for the lab.

## Facts found
- Nothing is flashed or measured since 2026-10-12; all code below is tested against fakes only.
- The gachapon and the lift have NO encoder (user 2026-10-22, A47-12). The lift starts with
  `LIFT_HAS_ENCODER 0` (firmware/config/esp32_hardware_lift_module.h): GOTO reaches only the
  bottom and top stage. "CFG encoder 1" turns it back on if one is fitted.

## Next (in this order on the day)

### 0. PC first (no robot needed, 10 min)
- [ ] `git pull` main, `python tools/systems.py build`, rebuild MiceHub.exe with
      `python -m PyInstaller --clean --noconfirm MiceHub.spec`, restart, check /api/version.
- [ ] Gachapon hub: open /app/gacha/ and /app/all-jao/, spin the wheel, see the toast (gachapon.md Next 1).
- [ ] Friend's face app + our faces watcher + Photobooth together; time a name per source
      (friend-face-server.md).
- [ ] Cheer dances (A48-23/24): `pip install mujoco`; copy the private v5 dances from the project
      files cheer/*_v5.{json,yaml} to code/.local/cheer_rig_1027/ (never git); open one in Studio,
      tick "Play like the real servos", look at the "Speed limit with music" list. Watch in 3D:
      `python -m tools.nong_sim.play .local/cheer_rig_1027/come_and_cheer_left_v5.yaml --robots 3 --view`.
      Film rounds with the song (cut to the dance's part, 5 s in for come_and_cheer):
      `python -m tools.nong_sim.record <v3.yaml> <v4.yaml> <v5.yaml> --music <song.mp3> --music-start 5`
      (films in .local/sim_videos, stops at 20 GB). Results: docs/experiments/2026-10-27_music_pace.md.
- [ ] Re-check the saved sequences with the PC's own rig at the new 10 mm gap (Studio marks them red):
      VongSungKhwa, hello, NONO, WonderWomen, all_move, Looong flagged more at 10 mm on the default rig.

### 1. Gachapon board (A47-5, gachapon.md Next 2)
- [ ] Flash `mice_gacha` (USB or OTA); PIN motor_a/motor_b if not 25/26; hall on GPIO33.
- [ ] Slots = 4 (CAD). Measure how many pockets until a ball drops (GCFG drop; default 2).
- [ ] Motor speed and settle time; a jam stops it (hall timeout, no encoder).
- [ ] Add the machine on Prize machines; one real dispense from the hub, from Voice, from a game win.

### 2. Nong robot (hotspot "manny", RS485 COM21) - robot-tests.md, robot-hotspot-live.md
- [ ] A45-11 / robot-tests.md 1-5: palm flip per hand, last.yaml from http://nong.local/,
      OTA, TALK ON with the phone mic after reboot, video sound on the robot.
- [ ] A46-2: saved motions, speech gestures / RRT detours, video copying, skeleton - small moves first.
- [ ] A26-99: play LhongMarePing, read PERF? right after the song starts.
- [ ] A26-77: anything still untested from the 2026-09-21 hardware list.
- [ ] A48-6 / robot-tests.md 7: Studio rig with the CAD's sizes and shoulder spots: put the robot
      at home and at 3 poses, compare with Studio (simple shapes and CAD model). If the real arms
      match the CAD better, add "joints" to urdf_view.json rigFromCad and press the button again.
- [ ] A26-71: shrug angle at full left / middle (90) / full right -> calibrate, save PDF.
- [ ] A26-92: RELAX not releasing TD8135MG (user: diagnose only, do not fix yet).
- [ ] A16-1: the 4-bar's own curve with a ruler.
- [ ] A20-3: one nong on two ESP32 boards (link + peer), needs 2 boards + RS485 pair.
- [ ] A48-23 fast moves with music (user 2026-10-27: the 60 deg/s cap came after the arm hit
      something on 2026-09-17; start slow, raise step by step). Flash the A48-23 firmware first.
      Hand on STOP the whole time (Studio Stop, or type `STOP`: it also ends the fast pace).
      In Studio's Timing card set "Speed limit with music" for one cheer dance (cheer v3), then
      Save to robot and play it, at each step: 90, 180, 270 deg/s, then 0 (the servos' top speed).
      `PACE?` during the song must say `PACE MUSIC cap=...`, and after it `PACE NORMAL cap=60`.
      Watch the hands passing each other and the elbows; stop at the first knock, buzz or
      brown-out and write the last good number here. That number is the user's choice for
      music_dps (`CFG music_dps N`), never higher than that.
- [ ] A48-24: measure servo delay and speed-up per joint (film a 90 deg step at 240 fps, or
      read the board's position if it has one) and put them in Setup > rig (delay ms,
      speed-up deg/s2); Studio's "Play like the real servos" and tools/nong_sim use them.

### 3. Lift board
- [ ] A7-8 / A24-10: RGB strip (RGB 255 0 0, RGB EFFECT rainbow) and speaker (PLAY, VOL).
- [ ] Lift has no encoder: UP / DOWN to the limit switches, GOTO 0 and GOTO top only.

### 4. Several devices
- [ ] A13-8: update a module from a phone on WiFi.
- [ ] A13-4: second PC on the same WiFi.
- [ ] A9-2 / A9-3 (optional): TV legibility at 3 m, keyboard / remote only.

### 4b. Camera boards (cam support thread 2026-11-21, nothing below was tried on a board)
- [ ] Flash `mice_cam` on any AI-Thinker/ESP-EYE/M5Stack/WROVER/T-Journal board: `CAM` shows the right `board=`; `CAM BOARD <name>` then REBOOT picks it; `CAM BOARD AUTO` clears it.
- [ ] Flash `mice_cam_s3` on each S3 camera board owned (S3-EYE/Freenove, XIAO S3 Sense, FireBeetle S3, S3-CAM): picture arrives, `board=` right, PSRAM report (`psram=`), web page loads under load (the classic PSRAM+AsyncTCP crash may or may not exist on S3).
- [ ] OV3660 / OV5640 sensors: start size, no corrupted lines.

### 5. A person at the PC (person-tests.md, voice-human-tone.md)
- [ ] Real microphone: 3 Thai lines, what it heard, time to sound; room echo with the robot speaker.
- [ ] Camera-to-name time with an enrolled person (A45-12).
- [ ] Listen to the voice feeling samples; change Speaking manner if one sounds wrong.

## Not hardware, waits on someone else (not for the lab)
- A45-10 / voice-keys.md: the user's own Google AI Studio and Groq keys.
- Friend: docs/gacha/friend_requests.md (Thai list already sent through the user).
- A26-73 dropped (thesis only). A31-8 dropped: GPT made the URDF; A48-1 (Studio URDF view) uses it.
- A31-11 ai_panel / A0-33 bypass: user's tool settings.
- Thesis rows A21-17, A31-32: dropped (user 2026-10-12: no thesis work).

## Blocked
- Boards, the robot and a person: the user's lab time.

### From cleaned-up merged tasks (2026-12-11)
- [ ] (ai-calibration-1211.md) 2. After the Codex weekly reset (2026-12-11 19:09 +0700): one small fixed task set on gpt-6-luna, gpt-6.1-terra and
- [ ] (ai-calibration-1211.md) gpt-6.2-sol low; record tokens, percent and pass/fail. Stop below 20% of the weekly window.
- [ ] (ai-model-tiers-1202.md) 2. After Claude resets (21:00), ask Claude to confirm the Batch Full QC rule.
- [ ] (auto-headers-1211.md) 2. Delete this task file in a later PR.
- [ ] (camcaps-1202.md) Once `origin/main` fixes `Brain.health()` 7.34s slowdown (PR #325) and `C:` has >= 26 GB free: merge `origin/main`, run ONE full QC (`python qc/run_qc.py --quiet`), mark PR #337 ready + add `auto-merge`, then pull `main` in `E:/final_proj/mice/mice_system`, run `python tools/systems.py build`, `python -m PyInstaller --clean --noconfirm MiceHub.spec`, and `python tools/lab_menu.py --install-shortcut` to point Desktop shortcut to `mice_system`.
- [ ] (camcaps-1202.md) Tomorrow in the lab: double-click `MICE Lab Test` on Desktop (works now!) -> choose `[1]` with Logitech BRIO plugged in and human volunteers (distance 1-15 m, spoof, lighting).
- [ ] (cameras-hub-1123.md) 1. UI, languages, Help, friend file, systems.json, api index, full QC, PR, merge, PC exe rebuild.
- [ ] (chat-panel-spike-1210.md) Decide next spike step (e.g., test `agy --input-format stream-json` or Desktop DB bridge).
- [ ] (faq-strict-1202.md) Claude runs full QC once before readying the draft. Use the release build environment to rebuild MiceHub.exe with MiceHub.spec before deployment. The opt-in default remains disabled.
- [ ] (fast-lane-qc-1203.md) 1. NUC after the merge: `python tools/git_guard.py install`, `python tools/gemini_guard.py install`, `write_parent(create=True)` (asked through the coordinator).
- [ ] (fast-lane-qc-1203.md) 2. Camera GPU decode: measure with a real network camera and on the NUC, with video memory, before switching it on.
- [ ] (friend-ov-lane-1202.md) Full QC and merge review are downstream of this draft, per the quick-only scope. The unrelated untracked `tools/dispatch_after_reset.py` caused the local combined gate's sole failure. System verification passed on clean detached candidate `f50e81ab`.
- [ ] (friend-update-1201.md) 1. PC (after the NUC thread frees it, it will message): push ONLY local branch mice-hub-fields (9bae253) of All-Jao-Games; full QC on this branch; real Face_Regonize on a scratch port with hub env (check watcher /health loggedIn + accountRole); mark PR #299 ready + label auto-merge.
- [ ] (friend-update-1201.md) 2. Photobooth (user 2026-12-01 18:50: "edit it if it makes things work together"): code read only, nothing edited. Findings: /api/health already answers with no login (hub uses port 8121; the old 404 was port 8123). Pairing/admin cookies+CSRF are its core: do NOT add Bearer. Real collision = camera: the hub holds `pc:` while our watcher scans it (config/faces.json look), so the booth page's getUserMedia (frontend/src/shared/camera/camera.ts) can find it busy; Photobooth's own opencv reader releases after 20 s idle (modules/screen/opencv.py). Candidate additive change: opt-in camera-from-link (hub /api/dev/cam.stream) in camera.ts + tests, built + e2e on PC, released through their install-main flow (tagged release needed for C:\Photobooth\Main). First measure on the PC whether the collision is real.
- [ ] (help-cute-1122.md) Remaining images, QC (check_language, help drift, page_frame, board_frame), PR, rebuild MiceHub.exe (backup old to .local\backup).
- [ ] (help-friend-repos-1124.md) With explicit user authorization, push Photobooth add-mice-help at d11cffa and update draft PR #248 status. With explicit A59-2 QC release, claim the driver, run python qc/run_qc.py --quiet --done-file qc/friend-status-done.json in .local/mice-friend-doc, and merge PR #248 only after green full QC.
- [ ] (install-1201.md) 1. Read the PC report for #306 (real installs, targeted QC, full QC: known unrelated fails check_readme_routes in the single-branch clone, check_voice_first_sentence).
- [ ] (install-1201.md) 2. Mark ready, label auto-merge. 3. Tell the user the commands (all-in-one + per kind). 4. Once hardware thread's config/hardware_profiles.json lands, check the merge keys (id, match, runtimes, pipExtras, drivers, approxGB) still fit.
- [ ] (installer-e2e-1203.md) 2. After merge, run `Update MICE.bat` on NUC to pull onto `C:\Mice\mice_system`.
- [ ] (job-scheduler-1125.md) 1. Hub port is hardcoded 8642 in config/scheduler.json lease.hubUrl; pass the real port via env if the hub moves.
- [ ] (job-scheduler-1125.md) 2. Cameras: hub relay only pipes ffmpeg bytes (no decode in hub); camera GPU decode is in the friend app (see docs/friend/gpu_lease_request_2026-11-25.md).
- [ ] (job-scheduler-1125.md) 3. PC measurement: `python tools/perf_load.py` before/after with all apps running; chart.
- [ ] (kv-cache-1127.md) Nothing planned. A future round could re-create the model with num_ctx 1536 only if long-conversation history is proven short in real use.
- [ ] (lab-noncam-1202.md) 1. PC: `python tools/lab_noncam.py --ready`; build firmware images (nong, gacha); put dance file on robot SD.
- [ ] (llm-runtimes-intel-1202.md) Run the frozen-tree QC and browser checks. Only mark PR #318 ready and add auto-merge after full PC QC is green.
- [ ] (llm-runtimes-nvidia-1202.md) Coordinator: review PR and merge (or add `auto-merge` once `check_i18n` on PC webcam is cleared).
- [ ] (nuc-no-gpu-1201.md) 1. PC: bench --force (CUDA present: reference ct2 CUDA fp16), verify verdict picks GPU.0 beam 5 and log line.
- [ ] (nuc-no-gpu-1201.md) 2. Full QC on PC; mark ready + label auto-merge.
- [ ] (nuc-no-gpu-1201.md) 3. Real MSI Cubi: the Voice starts the bench by itself on first Thai load (needs internet + 8 GB free).
- [ ] (person-tests.md) 1. Real microphone: speak 3 / 5-10 s Thai lines on the Voice page; note what it heard and how long until sound.
- [ ] (person-tests.md) 2. Room echo and the robot's speaker by ear (does it hear itself?).
- [ ] (person-tests.md) 3. Camera-to-name time with an enrolled person walking in front of the camera.
- [ ] (scale-ids-1121.md) 1. Lab: compile `pio run -e mice_nong -e mice_cam -e mice_lift -e mice_blank`, QEMU check_qemu_bus.
- [ ] (scale-ids-1121.md) 2. Hardware owner for a gateway's second UART (calls setDownstream / onDownstreamLine).
- [ ] (scale-ids-1121.md) 3. DONE in this branch: Modules tab card "Board numbers" (hub_busmap.py, web/home/parts/busmap.*, help transports.html, check_busmap_screen). STILL TODO: send commands to a board by its path (usb_cmd route `usb:COM:>12>7`), and rebuild MiceHub.exe on the PC.
- [ ] (scale-ids-1121.md) 4. Measure real relay-hop delay (sim assumes 4 ms), MAX485 32-node limit, WiFi join storm.
- [ ] (speed-up-code-1201.md) 1. Re-measure hub lists on the PC with real boards (lab session). 2. Voice /ask and /transcribe under load (GPU-bound; scheduler already in).
- [ ] (test-everything-1122.md) 1. Coordinator merges PR #204. Then TV VM restore by a person (see results file, section 5).
- [ ] (themes-1123.md) 1. On branch claude/themes-note-1123: run `python qc/run_qc.py --quiet themes language`; if green, push and open a PR (no gh on PC: use the github.com compare link, or the cloud thread merges), then merge per standing approval.
- [ ] (themes-1123.md) 2. Gemini 4 review of .local/theme-review/*.png: run agy with `--add-dir` for the folder only (user approved all bash 2026-11-23); verify findings against the screenshots; fix real ones only in shared/web/themes/<id>/theme.json or svg art; run `qc theme_packs themes theme_contrast`.
- [ ] (vm-shortcut-check-1205.md) Run a fresh quick VM with the merged Winget and shortcut changes. Keep Python and OS differences visible.
- [ ] (voice-user-clips-1106.md) 1. A person listens to .local/voice_source/spark_test/ (spark_A/B/C_*.wav vs edge_*.wav): does it sound like the user? CER cannot say.
- [ ] (voice-user-clips-1106.md) 2. Check the recording has only the user's voice (it is a talk with another person); speaker.py joins clips blind.
- [ ] (voice-user-clips-1106.md) 3. DONE 2026-11-06 (user said go): installed torch 2.11.0+cu128 and torchvision 0.26.0+cu128 into .local/tts_spark/venv (matches its torchaudio 2.11.0+cu128); server.py now starts on cuda:0 (RTX 5070 Ti) with no shim. Old note: fix the broken Spark venv (torchaudio 2.11+cu128 vs torch 2.15 cpu in user site): the feeling server does not start today without a shim.
- [ ] (voice-user-clips-1106.md) 4. To use: copy clips to <data>/voice_profiles/<character>/voice/, run speaker.py, set reference.enabled / events in a per-PC override.
- [ ] (web-entries-1203.md) 1. Finish the matrix (tools/entry_check.py), QC, full gate, merge, tell the NUC thread.
