# Gachapon prize dispenser (firmware + hub app + voice)

Owner: claude
Status: doing
Lease-until: 2026-12-25 11:11 +0700
Conversation: e4b01439
Updated: 2026-12-25 10:26 +0700
Branch: claude/gacha-bench
Last commit: 5bc6b34a
Plan: A47-1 firmware, A47-2 hub app, A47-3 voice, A47-4 friend list, A47-5 [hw] bench

## Goal
User 2026-12-24 (Thai, summarised): two real boards are on the bench. Stop smoothly on the hall (ramp, not pulses);
only the very first dispense turns 2 pockets slowly, later 1 pocket fast; the hub page shows each board,
stage, hall reading and magnets passed. Only gacha-1 has a mechanism, gacha-2 is a bare board.
The user is rewiring: no motor commands until they say so.

Earlier goal:
User 2026-10-22 (Thai, summarised): a new ESP32 module that hands out prizes.
Motor + everything the other modules have (RS485, WiFi/AP, web admin/admin123,
OTA, module name, many machines at once) except the SD card. One hall sensor
on GPIO33 at the receive position; 4 magnets on a 4-slot holder (= all slots
now, configurable). The item arrives from the back into the slot at the hall
and does NOT drop yet; "dispense" turns hall-to-hall, counting magnet passes,
until it drops. Module web page: rotate 1 / N slots, dispense, count, set
magnets, event name, event open/closed, stock (loaded, add more). Simple
external API (HTTP + RS485). Then: hub app (several machines, item type per
machine, fallback to a same-type machine + tell the person, out-of-stock /
dispense-done webhooks, per-event rules incl. times per person, special
Face_Regonize names, admin force still counted, rules local or from Google
Sheets with a sample layout, log everything); voice (which answers give
which item, question topics to CSV + charts in a Voice tab); list for friend.
SolidWorks: E:\final_proj\mice\model\gachapong (read only, never in git).
Lab window ended 14:00Z 2026-10-22: do NOT flash; the PC RC session flashes.

## Doing now
claude 2026-12-24 21:05 (claude/gacha-bench), saved while the user leaves the lab. PR 681 is a DRAFT on purpose:
back-and-forth centering and the stall push are sim tested only. `--changed` QC PASS 7846/0 and QEMU (firmware 84/0, peripherals 24/0, bus 12/0): run 2026-12-25.
Bench: build md5 d553d26e: prize 1 PASS, prize 2 jam (reversed too far). Build md5 d4d5ad5c: seq 16 jam,
wheel did not turn, 0 magnets. The user says power dropped around then, so motor power may be the cause;
start torque is NOT proven. Back at the lab: repeat seq 16 on the same build first, then flash the new one.
Newest build: firmware/.pio/build/mice_gacha/firmware.bin md5 de37d490bfed8badf1464238aacc6403 (1451232 bytes).
Test: several dispenses in a row, each `done` + at_hall after the pause; note jam_why, stall_pwm, seek_slips;
then move the wheel off the magnet by hand and press "to loading" (GHOME).
Files (why; how checked):
- apps/gacha/help/en.html (page, live status and help in 4 languages; web and i18n checks, check_docs)
- apps/gacha/help/ja.html (page, live status and help in 4 languages; web and i18n checks, check_docs)
- apps/gacha/help/th.html (page, live status and help in 4 languages; web and i18n checks, check_docs)
- apps/gacha/help/zh.html (page, live status and help in 4 languages; web and i18n checks, check_docs)
- apps/gacha/index.html (page, live status and help in 4 languages; web and i18n checks, check_docs)
- apps/gacha/lang/ja.json (page, live status and help in 4 languages; web and i18n checks, check_docs)
- apps/gacha/lang/th.json (page, live status and help in 4 languages; web and i18n checks, check_docs)
- apps/gacha/lang/zh.json (page, live status and help in 4 languages; web and i18n checks, check_docs)
- docs/CHANGELOG.md (change-log entry and web look proof; check_changelog)
- docs/changelog/entries/2026-12-24-gacha-live-status.md (change-log entry and web look proof; check_changelog)
- docs/changelog/entries/2026-12-24-gacha-smooth-stop.md (change-log entry and web look proof; check_changelog)
- docs/changelog/looks/gacha-bench.json (change-log entry and web look proof; check_changelog)
- firmware/COMMANDS.md (command and settings reference; check_docs, firmware build)
- firmware/config/commands.json (command and settings reference; check_docs, firmware build)
- firmware/config/esp32_hardware_gacha_module.h (command and settings reference; check_docs, firmware build)
- firmware/src/modules/gacha/GachaMath.h (motion and status; check_gacha_motion, native tests)
- firmware/src/modules/gacha/GachaModule.cpp (motion and status; check_gacha_motion, native tests)
- firmware/src/modules/gacha/GachaModule.h (motion and status; check_gacha_motion, native tests)
- firmware/src/web/WebUI.h (motion and status; check_gacha_motion, native tests)
- firmware/test/test_logic/test_main.cpp (native tests)
- handoff/tasks/gachapon.md (this task)
- qc/checks/check_gacha_motion.py (tests of the change above)
- qc/data/gacha_motion.cpp (tests of the change above)
- qc/lib/fake_serial.py (tests of the change above)

Added 2026-12-24 after the user reported it: a magnet the holder slid back past is not counted again
(check_gacha_motion fails without the fix). Still to do on the mechanism: flash gacha-1, check `GCFG?`
says drop 1 (old saved settings can say 2), then several prizes in a row.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 287498ee

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/gacha/help/en.html` | - | modified | not run | 7c1a2d5b |
| `apps/gacha/help/ja.html` | - | modified | not run | 7c1a2d5b |
| `apps/gacha/help/th.html` | - | modified | not run | 7c1a2d5b |
| `apps/gacha/help/zh.html` | - | modified | not run | 7c1a2d5b |
| `apps/gacha/index.html` | - | modified | not run | 3d62a6e4 |
| `apps/gacha/lang/ja.json` | - | modified | not run | 38d609ae |
| `apps/gacha/lang/th.json` | - | modified | not run | 38d609ae |
| `apps/gacha/lang/zh.json` | - | modified | not run | 38d609ae |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-24-gacha-back-and-forth.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-24-gacha-live-status.md` | - | added | not run | d0e34d1f |
| `docs/changelog/entries/2026-12-24-gacha-smooth-stop.md` | - | added | not run | 83cd039e |
| `docs/changelog/looks/gacha-bench.json` | - | added | not run | 0cfe58fb |
| `firmware/COMMANDS.md` | - | modified | not run | uncommitted |
| `firmware/config/commands.json` | - | modified | not run | d0e34d1f |
| `firmware/config/esp32_hardware_gacha_module.h` | - | modified | not run | uncommitted |
| `firmware/src/modules/gacha/GachaMath.h` | - | modified | not run | 06c5c469 |
| `firmware/src/modules/gacha/GachaModule.cpp` | - | modified | not run | uncommitted |
| `firmware/src/modules/gacha/GachaModule.h` | - | modified | not run | uncommitted |
| `firmware/src/web/WebUI.h` | - | modified | not run | d0e34d1f |
| `firmware/test/test_logic/test_main.cpp` | - | modified | not run | d0e34d1f |
| `nong/main_python_set_nong/models/qc_lupper.stl` | - | added | not run | uncommitted |
| `qc/checks/check_gacha_motion.py` | - | modified | not run | uncommitted |
| `qc/data/gacha_motion.cpp` | - | modified | not run | uncommitted |
| `qc/lib/fake_serial.py` | - | modified | not run | 83cd039e |

## Done
- A47-1 firmware written: firmware/src/modules/gacha/, env mice_gacha builds (71.3% flash), web cards, COMMANDS.md, commands.json, native tests. Not on hardware.
- plan rows A47-1..5 added (heading # A47 in PLAN).
- QC full 7682/6 then the 6 fixed or flaky: plan heading, systems map (fw-gacha), designer-first crash (parallel file race), rs485 census + show clock timing (pass alone).

- PR #57 merged (firmware A47-1).
- A47-2 hub app: main_python/gacha.py (brain), hub_api_gacha.py (routes /api/gacha/*), apps/gacha/index.html, config/gacha.json, docs/gacha/ (README API + webhooks, sample CSV = sheet layout, apps_script.gs write-back), help section. Rules + logs in .local/gacha/ (names, git-ignored).
- A47-3 voice: hub voice_proxy -> hub_api_gacha.voice_after_ask -> voice_prizes.py: topic per question (config/voice_topics.json), CSV .local/voice/questions.csv, prize rules config/voice_prizes.json (off by default; switch on the Prize machines page), Voice > Questions tab charts (/api/questions).
- A47-4: docs/gacha/friend_requests.md (+ copy in project files friend_api/).
- A47-21 (PR #84): check_gacha_routes proves the hub reaches a machine on its own USB cable,
  on the RS485 bus and over WiFi (login), and counts a bare stand-in ESP32's `timed` turn
  (GCFG fallback <ms>) as given (config/gacha.json given_results). Fakes only; real RS485 untested.
- check_gacha (24 asserts, fake boards ids 70/71 in fake_serial) proven by sabotage (fallback, auth).

## Next
1. After PR #60 (A47-6..9: game wins, app keys, Voice topics) on the PC: rebuild MiceHub.exe with
   the spec, open /app/all-jao/, add a row on Prize machines > Games that give a prize, spin the
   wheel and see the toast + the board turn. Their :8080 settings do not carry to /play/all-jao/.
   Friend asks (Thai): docs/gacha/friend_requests.md.
   A47-10 (audit, PR after #60): a kind may name substitutes (Kinds > When it runs out, give
   instead); each machine row has "its own page"; Google Form sample docs/gacha/form_sample.gs.
   Audit table: /mnt/project-files/gacha/audit_2026-10-22.md.
   A47-11 encoder code was REMOVED again by A47-12 (user 2026-10-22: no encoder on the
   gachapon or the lift). The hall + magnets alone decide where it stops.
2. A47-5 on the bench (PC RC session): flash mice_gacha over USB/OTA, PIN motor_a/motor_b if not 25/26, measure drop pockets (GCFG drop), speed, settle; add the machine on the Prize machines page; rebuild MiceHub.exe (spec) so the new page and routes ship.

## The machine's CAD (read-only, 2026-10-23, claude:xdlrot)
- `E:/final_proj/mice/model/gachapong/8_10_2026` (SolidWorks, NOT in git; never copy it in).
  Sizes from its `stl/` export, in mm (bounding boxes):
- **4 slots**: `gacha_tube` x4, outer ~76 mm, 70 mm tall, centres 100 mm from the shaft,
  90 deg apart, on a turning `gacha_shaft_spinner` (80 mm across) - one capsule kind per tube.
- Plates: top + bottom 350 x 350 x 8.5, two middle 300 x 300 x 8.5; plates span ~95 mm
  (bottom at ~154, top ~248 on the model's axis). Walls 246.7 x 76.5 (3 plain sides, one
  `gacha_wall_cover_hole` side = the way out), 4 base covers 211 x 46.5 x 14.
- Drive: Namiki 22CL-3501PG geared motor (the user says: no encoder fitted), D20L25 jaw coupler (5 mm / 8 mm
  shafts), bearings 6810-2RS + 608ZZ, SKF AXK1730 thrust bearing.
- Not readable without SolidWorks: tube inner diameter (capsule size), gear ratio, the
  hole's exact size. Firmware slot count should be 4 unless the build differs.

## Blocked
- A47-5 needs the board on the bench (user).

## Plan review
- Round 1, gemini: CHANGES
  - 1. Unrelated work from other branches is mixed into [gachapon.md](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/handoff/tasks/gachapon.md#L44-L61) (`lab-nong-1224.md`, `web-audit-jump-1218.md`, [MICE.css](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/shared/web/MICE.css), [experiment-records.md](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/docs/experiments/experiment-records.md), `PLAN.html`, `plan_state.js`, all mislabeled as QC tests) while omitting the actual changelog entries; rebase onto clean `origin/main` so PR 674 and `lab-nong-1224` are not overwritten or conflicted.
  - 2. Stale `learnedArea_` bug in [GachaModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/modules/gacha/GachaModule.cpp#L609-L656): `GCFG CLEAR` clears `learnedArea_` in RAM but skips `saveCounts()` (`area` at [GachaModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/modules/gacha/GachaModule.cpp#L790)), so rebooting reloads the old value ([GachaModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/modules/gacha/GachaModule.cpp#L838)); `GCFG` changes to `magnets`/`slots`/`dir`/`center_speed`/`active_low` never reset `learnedArea_`, and `pwm_ <= dead` ([GachaModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/modules/gacha/GachaModule.cpp#L93-L95), [GachaModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/modules/gacha/GachaModule.cpp#L333)) zeroes it out, breaking smooth braking.
  - 3. Instant motor reversal in `GCALIB` at [GachaModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/modules/gacha/GachaModule.cpp#L217-L223): `CALIB_SPAN` calls `motorOff()` and immediately calls `motor_->spin(-dir_ * centerSpeed_)` on the same tick with no rest phase (unlike `CALIB_REVERSE -> CALIB_REST`).
  - 4. Missed bench NVS step in [gachapon.md](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/handoff/tasks/gachapon.md#L33): flashing `gacha-1` preserves old NVS `drop` ([GachaModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/modules/gacha/GachaModule.cpp#L802)), which previously defaulted to `2` ([COMMANDS.md](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/COMMANDS.md#L835)), so setting only `overshoot 0 / return 0` leaves later dispenses turning 2 pockets instead of 1 — also set `GCFG drop 1` (or `GCFG CLEAR` after fixing `area` persistence).
  - 5. Missed UI parity and polling bug: [WebUI.h](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/web/WebUI.h#L511-L570) lacks a `GPRIME RESET` control and neither UI shows `primed`; [index.html](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/apps/gacha/index.html#L526-L546) polls `/api/gacha` every 2s across all tabs (querying every board even off `machines`) and sets green `"Live again"` on recovery even when 0 machines answer.
  - 6. Missing tests: [check_gacha_motion.py](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/qc/checks/check_gacha_motion.py#L32-L41) and [gacha_motion.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/qc/data/gacha_motion.cpp#L302-L320) never test `GDISPENSE`, `GPRIME RESET`, `GEVENT RESET` (`primed_` on `done`/`timed`/`jam`/`stopped`) or `GCFG`/`CLEAR` for the 6 new keys and `learnedArea_`; [check_gacha_ui.py](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/qc/checks/check_gacha_ui.py) never tests `pollLive()`, `Magnets passed`/`Board`, the 6 new tuning inputs, or `GPRIME RESET`.
- Round 2, gemini: CHANGES
  - 1. Unfixed instant motor reversal in [GachaModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/modules/gacha/GachaModule.cpp#L215-L222): `CALIB_SPAN` calls `motorOff()` and immediately calls `motor_->spin(-dir_ * centerSpeed_)` on the same tick with no rest phase (unlike `CALIB_REVERSE -> CALIB_REST` at lines 195-208).
  - 2. `learnedArea_` / `skipNear_` bugs in [GachaModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/modules/gacha/GachaModule.cpp#L95-L96): when `pwm_ <= dead` (`centerSpeed_ * 2 / 3`, legal via `GCFG`), `area_` stays `0` and line 344 zeroes `learnedArea_` (breaking braking and `skipNear_`); at lines 328-337 `skipNear_` resets `area_ = 0` without clearing `decelStart_ = 0` (trapping `brake_at < 50` runs at creep speed).
  - 3. Dropped changelog text in [2026-12-24-gacha-smooth-stop.md](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/docs/changelog/entries/2026-12-24-gacha-smooth-stop.md#L8-L11): [changelog.py](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/tools/changelog.py#L90) matches only the first `Problem:`/`Method:` via `re.search`, so the second pair (the slide-back fix) is silently missing from [CHANGELOG.md](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/docs/CHANGELOG.md#L143-L146).
  - 4. Unfixed UI gaps: [WebUI.h](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/web/WebUI.h#L455-L512) has no `GPRIME RESET` button, neither [WebUI.h](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/src/web/WebUI.h#L1158-L1190) nor [index.html](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/apps/gacha/index.html#L490-L510) displays `primed`, and [index.html](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/apps/gacha/index.html#L518) still shows green `"Live again"` on recovery even when 0 machines answer (contradicting `load()` at line 473).
  - 5. Stale fake/doc defaults: [fake_serial.py](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/qc/lib/fake_serial.py#L675) still returns `"drop": 2` (omitting `primed` and the 6 new `cfg` keys) and accepts invalid `GPRIME` args at line 706 without updating state; [COMMANDS.md](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/firmware/COMMANDS.md#L835) also still shows `"drop":2` despite `GACHA_DROP_SLOTS` changing to `1`.
  - 6. Unfixed missing tests: [check_gacha_motion.py](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/qc/checks/check_gacha_motion.py#L35-L43) and [gacha_motion.cpp](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/qc/data/gacha_motion.cpp#L311-L329) still skip `GDISPENSE`, `GPRIME RESET`, `GEVENT RESET`, and `GCFG`/`CLEAR` for the 6 new keys; [check_gacha_ui.py](file:///E:/final_proj/MICE/mice_system/.staging/gacha-bench/qc/checks/check_gacha_ui.py) is untouched and never tests `pollLive()`, `Magnets passed`/`Board`, the 6 new tuning fields, or `GPRIME RESET`.
Plan decision: claude - go on. Fixed from rounds 1-2: stored pocket length (CLEAR, settings, zero area), brake reset after the skipped magnet, change-log text, drop default in docs and fake, polling only on the open tab, real file list. Left as is: GCALIB reverses at creep speed with no rest (low duty, hub-only setup step), no GPRIME RESET button on the board page (command and GEVENT RESET do it), more UI and command tests later.
