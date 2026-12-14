# Lift: 2-panel 3-wire MOSFET RGB without SD card

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: 245ad1af-df00-4a22-a61d-bfadb8bb1bee
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 23:59 +0700
Branch: gemini/lift-rgb-mosfet-1214
Last commit: 8c3546a3
Plan: -

## Goal
เปลี่ยน Lift module จากไฟ WS2812B 1 เส้นเป็นไฟ RGB แบบ 3 เส้น (R, G, B) ต่อเข้า MOSFET 2 แผง (6 ช่อง PWM), ไม่ต้องใช้ SD card บน Lift (เก็บ sequence บน LittleFS internal flash แทน), และสั่งผ่านเว็บได้ทั้งแบบแยกสี 2 แผงและแบบสีเดียวกัน (sync)

## Requirements and decisions
- 2026-12-14 (user): Lift ไม่ต้องมี SD card -> ปิด SD บน `mice_lift` (`sdCs/sdSck/sdMiso/sdMosi = -1`) เพื่อคืนขา `18, 19, 23` มาใช้ร่วมกับ `13, 25, 26` เป็น 6 ช่อง PWM (`rgb1_r/g/b = 13/25/26`, `rgb2_r/g/b = 18/19/23`) และเก็บ sequence บน LittleFS internal flash แทน
- 2026-12-14 (user): สั่งไฟ 2 แผงผ่านเว็บได้เหมือนเดิม โดยทำให้ 2 แผงทำคนละสีได้ (`RGB 1|2 r g b`, `RGB1`, `RGB2`) และทำสีเดียวกันได้ (`RGB r g b`, `RGB SYNC on|off`)

## Doing now
Pushing merge + 4-language Help translation fix for PR #528 so GitHub `full-qc` and `auto-merge` complete cleanly.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 8f93b9bb

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/cloud_board.json` | - | added | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/PLAN.html` | - | modified | not run | 852363b3 |
| `docs/changelog/entries/2026-12-11-nong-audio-buffer.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-cloud-pr-tracking.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-fix-ota-reboot-wait.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-hide-bg-popups.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-hide-watchdog-hub-spawn.md` | - | added | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-lift-dual-mosfet-rgb.md` | - | added | not run | 852363b3 |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `docs/plan_state.js` | - | modified | not run | 852363b3 |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/fw-registry.md` | - | modified | not run | 852363b3 |
| `docs/systems/qc.md` | - | modified | not run | 852363b3 |
| `firmware/COMMANDS.md` | - | modified | not run | 852363b3 |
| `firmware/config/commands.json` | - | modified | not run | 852363b3 |
| `firmware/config/esp32_hardware_lift_module.h` | - | modified | not run | 852363b3 |
| `firmware/platformio.ini` | - | modified | not run | 852363b3 |
| `firmware/src/core/AudioPlayer.cpp` | - | modified | not run | uncommitted |
| `firmware/src/core/HwConfig.cpp` | - | modified | not run | 852363b3 |
| `firmware/src/core/HwConfig.h` | - | modified | not run | 852363b3 |
| `firmware/src/core/SDStore.cpp` | - | modified | not run | 852363b3 |
| `firmware/src/core/SDStore.h` | - | modified | not run | 852363b3 |
| `firmware/src/modules/lift/LiftModule.cpp` | - | modified | not run | 852363b3 |
| `firmware/src/modules/lift/RgbStrip.cpp` | - | modified | not run | 852363b3 |
| `firmware/src/modules/lift/RgbStrip.h` | - | modified | not run | 852363b3 |
| `firmware/src/web/WebUI.h` | - | modified | not run | 852363b3 |
| `handoff/tasks/cloud-board-1213.md` | - | added | not run | uncommitted |
| `handoff/tasks/hide-bg-popups-1214.md` | - | added | not run | uncommitted |
| `handoff/tasks/nong-audio-buffer.md` | - | added | not run | uncommitted |
| `main_python/web/help.html` | - | modified | not run | 852363b3 |
| `main_python/web/help/parts/lift.html` | - | modified | not run | 852363b3 |
| `main_python/web/hub.html` | - | modified | not run | 852363b3 |
| `main_python/web/rgb.html` | - | modified | not run | 852363b3 |
| `qc/checks/check_handoff_live.py` | - | modified | not run | uncommitted |
| `qc/checks/check_rgb_pin.py` | - | modified | not run | 852363b3 |
| `qc/data/lift_motion.cpp` | - | modified | not run | 852363b3 |
| `shared/web/lang/help/ja.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/th.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/zh.json` | - | modified | not run | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |
| `tools/lab_tests/ota.py` | - | modified | not run | uncommitted |
| `tools/rc_watchdog.ps1` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `firmware/config/esp32_hardware_lift_module.h:13-18` - Lift RGB defaults: `RGB1_R/G/B = 13/25/26`, `RGB2_R/G/B = 18/19/23`.
- `firmware/src/core/HwConfig.cpp:130-145` - `mice_lift` sets `sdCs/sdSck/sdMiso/sdMosi = -1` so pins `5, 18, 19, 23` are not claimed by SPI/SD.
- `firmware/src/core/SDStore.cpp:17-35` - When SD pins are `-1`, mounts `LittleFS` internal flash for `/moves`, `/data`, `/music` sequences; `AudioPlayer::openTrack_` checks `sd_->hasSdCard()` before using `AudioFileSourceSD`.
- `firmware/src/modules/lift/RgbStrip.cpp` - 6-channel LEDC PWM (`ch 8..13`, 5kHz, 8-bit) supporting `RGB r g b` (sync), `RGB 1|2 r g b` / `RGB1` / `RGB2` (independent), `RGB SYNC on|off`, and effects (`solid`, `rainbow`, `chase`, `breathe`, `off`).

## Done
- Implemented dual 3-wire MOSFET RGB driver (6 LEDC PWM channels: `13/25/26` + `18/19/23`), disabled SD on `mice_lift` (`sdCs=-1`) with LittleFS sequence storage fallback, and added per-panel + sync controls in `LiftModule`, `WebUI.h`, `rgb.html`, `COMMANDS.md`, and `help/parts/lift.html`.
- `python qc/run_qc.py --changed --quiet` -> **QC PASS 5489 passed, 0 failed in 254.3s** (initial).
- 2026-12-14 (gemini:245ad1af): merged `origin/main` (`b4b5a6c6`), rebuilt `docs/CHANGELOG.md` to resolve merge conflict, and added all 6 per-text-node `th`/`zh`/`ja` translations in `shared/web/lang/help/{th,zh,ja}.json` for `lift.html` RGB panels block (verified 0 untranslated text nodes + `check_help_links check_changelog check_systems check_ota`: **130 passed, 0 failed**).

## Next
1. GitHub `full-qc` and `auto-merge`.

## Blocked
- nothing
