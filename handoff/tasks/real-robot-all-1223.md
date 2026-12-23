# Run every remaining real-robot test on nong 67

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: project thread try-all-poses
Lease-until: 2026-12-23 22:02 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 20:02 +0700
Branch: claude/real-robot-all-1223
Last commit: daab359c
Plan: -

## Goal
"ถ้าทีงานใช้น้องใช้น้องได้หมดเลยนะลองทุกท่าอะไรหมดแล้วหรอ" (run every remaining real-robot test on nong 67, every pose and show).

## Requirements and decisions
- 2026-12-23, user, project thread: use the robot for all work that needs it; try every pose and everything not tried yet.
- 2026-12-24, user, project chat: finish all leftover work; lab-only items are listed for the next visit.
- 2026-12-17, user, project chat: standing permission to run the real nong robot including arm motion; camera on, start slow for a new motion file, STOP + HOME at the end.

## Doing now
Waiting for the lab: the crash cause is unknown until the core dump is read (2026-12-24).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 5d786b05

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/experiments/experiment-records.md` | OTA, netdrop, RS485, listing, SD, audio results | modified | hardware, recorded values | uncommitted |

## Facts found
- Do not play LhongMarePing.show.yaml: it collides in Studio.
- Camera index 0 is the laptop camera (black on 2026-12-23); index 1 shows a phone-camera placeholder.

## Done
- OTA, network drop, RS485, paged listing, SD read-back 8/8, /moves integrity.
- All 10 joints over their collision-free range, 5 saved sequences, 4 shows (see experiment records 2026-12-23).
- Test files deleted from the robot SD; robot left at home.

## Next
1. In the lab, robot powered: install firmware from main (has CRASH?, PR 624) by OTA over WiFi. OTA keeps the coredump partition.
2. Send `CRASH?` over RS485 or WiFi before another crash overwrites the dump.
3. Check that `elf=` starts 3a3e0e42 (the build that crashed), then decode: `xtensa-esp32-elf-addr2line -pfiaC -e .local/crash_1223/firmware.elf <pc and bt>` (the ELF is on the lab PC, not in git).
4. If it says CRASH none: connect the ESP32 USB cable, log serial, replay /show_en_s.yaml until it panics.

## Blocked
- Needs the robot powered and someone in the lab: the steps under Next.
- Needs more hardware or a person: TV by-eye items, ESP-NOW mesh (second board), BRIO camera, gachapon board, speaker sound by ear.
