# Lab day: every test that needs a board, the robot or a person

Owner:
Updated: 2026-12-11 04:25 +0700
Branch: main
Last commit: -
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

## Experiment queue by safety (user 2026-12-11: many experiments, not always at the PC)

Login after a board or laptop restart: `.local/lab_1211/robot_login.py` (the person runs `setup` once).

### A. No motion: an AI may run these alone
- Connectivity and health log: ping, RSSI, heap_min, boots, loop_max over a long idle run.
- File scan and download timing by size and folder position (done for MOVE, 2026-12-11).
- Read-only checks of board settings (PACE?, PERF?, safe_dps 190 against the documented 60: find the cause).
- RL songs in simulation: every clip now has a run (2026-12-12 audit: come_and_cheer, witsawa, 9xOEOfDo7NA, hgB_vo7PEdw, YJwyYWiMWHI, ctfNcvYev_U, entaneer_the_first, la_phu_phing, mor_chor_ramluek). Nothing left to run in simulation; only optional extra rounds (gain was under 2 % each time) and other cameras/takes of the lab videos.
- Firmware fix for the long MOVE scan: write, build, test in QEMU. Flashing waits for the person.

### B. Arm motion, servo power or flashing: only with the person at the robot who says go
- Four-view dance again with the song; the RL songs on the real robot (start at cap 60; files over 8 KB must be split first).
  RL real-robot list (all simulation-only so far, never played): en/lp/mc at 120 deg/s first (rl-songs-1211), be/cr/eg board sets cap 240 then 0 (rl-songs3-1211; cr120 has 4 Studio forearm flags), ef (rl-songs4-1212); audit dancer identity on the `center_candidate` references before any robot test.
- A45-11 palm flip, A46-2 saved motions and gestures, A26-99 LhongMarePing, A48-6 rig poses,
  A26-71 shrug, A26-92 RELAX (arms drop), A48-23 speed with music, A48-24 servo delay filming.
- Any flash or OTA.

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
- [ ] (ai-calibration-1211) After Codex weekly reset (2026-12-11 19:09 +0700): run fixed task set on gpt-6-luna / gpt-6.1-terra / gpt-6.2-sol low (stop <20% weekly).
- [ ] (camcaps-1202) Lab with Logitech BRIO + volunteers (1-15 m, spoof, lighting) via Desktop `MICE Lab Test` -> `[1]`.
- [ ] (chat-panel-spike-1210) Decide next spike step (`agy --input-format stream-json` or Desktop DB bridge).
- [ ] (fast-lane-qc-1203) NUC: `git_guard.py install`, `gemini_guard.py install`; measure camera GPU decode on NUC + network camera before enabling.
- [ ] (friend-update-1201) PC: measure Photobooth camera collision (`pc:` watcher vs booth `getUserMedia`).
- [ ] (installer-e2e-1203) NUC: run `Update MICE.bat` to pull onto `C:\Mice\mice_system`.
- [ ] (job-scheduler-1125) PC measurement: `python tools/perf_load.py` before/after with all apps running.
- [ ] (lab-noncam-1202) PC: `python tools/lab_noncam.py --ready`; build firmware (`nong`, `gacha`); put dance file on robot SD.
- [ ] (nuc-no-gpu-1201) PC: `bench --force` (verify CUDA GPU.0 beam 5); MSI Cubi: first Thai Voice load auto-bench (internet + 8 GB free).
- [ ] (scale-ids-1121) Measure real relay-hop delay, MAX485 32-node limit, WiFi join storm; gateway 2nd UART; command-by-path (`usb:COM:>12>7`).
- [ ] (speed-up-code-1201) Re-measure hub lists with real boards and Voice `/ask` + `/transcribe` under load.
- [ ] (vm-shortcut-check-1205) Fresh quick VM check of merged Winget and shortcut changes.
- [ ] (voice-user-clips-1106) Person listens to `.local/voice_source/spark_test/` (`spark_*.wav` vs `edge_*.wav`) and checks clip purity.
- [ ] (password-reset-1211) Flash one board with the new firmware, close the hub, run `python tools/reset_passwords.py --board COMx`; check admin/admin123 login and the hotspot password.
- [ ] (face-zones) Real-camera test with the FHD camera plugged in and a person in front of it (PR #692 merged).
- [ ] (lab-test-1219) When nong is reachable (CH340 adapter or hotspot manny): `python tools/rs485_test.py --dev usb:<COM>:67`, then OTA, SD, dance, netdrop, TV. Do not call `/api/files?dir=/moves` (PR #575 merged).
- [ ] (real-robot-all-1223) Robot powered: OTA firmware from main (has `CRASH?`, PR #624), send `CRASH?` over RS485 or WiFi, check `elf=` starts `3a3e0e42`, decode with `xtensa-esp32-elf-addr2line -pfiaC -e .local/crash_1223/firmware.elf <pc and bt>`, else log serial and replay `/show_en_s.yaml`.
