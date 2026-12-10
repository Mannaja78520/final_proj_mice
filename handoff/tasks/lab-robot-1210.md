# Lab 2026-12-10: nong tests, and Stop closes every app

Owner: claude
Conversation: project thread "lab tests + Stop" (claude)
Lease-until:
Status: doing
Updated: 2026-12-10 15:25 +0700
Branch: claude/lab-robot-1210
Last commit: this checkpoint
Plan: -

## Goal
User 2026-12-10 (translated): in the lab now with nong on this PC's hotspot and on RS485, run what is
needed; make sure the hub's Stop button closes every app (on the NUC it left the friend's Photobooth
and others running). Test on the laptop only; do not touch the NUC (in real use; the user says when
to deploy there).

## Doing now
PR 389: waiting for GitHub checks to merge it.

## File status
Baseline: origin/main 0b4f24dd

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/partner_stop.py`, `children.py`, `main.py`, `hub_api_apps.py`, `supervisor.py` | Stop ends every app | done | check_hub_stop, check_supervisor + sabotage; fakes only | this checkpoint |
| `config/partners.json`, `config/supervisor.json` | Photobooth stop script, stop wait | done | check partners | this checkpoint |
| `firmware/src/core/SeqScan.h`, `SequencePlayer.cpp`, `check_seq_stream.py` | dance files play again | done | check 30/0 + sabotage + real nong | this checkpoint |
| `tools/lab_tests/netdrop.py`, `fake.py` | follow the new address | done | check_lab_noncam + real nong | this checkpoint |
| Help (4 languages), changelog, systems docs, QC, records | match the change | done | build_web | this checkpoint |

## Facts found
- The hub's laptop hotspot "manny" can be switched by WinRT NetworkOperatorTetheringManager (no clicks).
- After a hotspot restart nong gets a new IP; address it by board id.
- Photobooth's run-main.ps1 records its processes in data/run/main-processes.json and exits.
- RS485 on COM9: no board answers (2026-12-10).

## Done
- Real Stop test on the laptop PASS: Face, All-Jao and Photobooth all closed in 3 s with the new code (old code left ports 8000, 5173, 4173 up).
- ESP-NOW both ways 50/50 (desk distance). COM10 board restored and boots its own program (backup D:\mice_test\com10_backup).
- Found and fixed: no sequence file played since the streaming parser (8debf3c2); verified on nong #67.
- Both dances played at 60 deg/s; no reboot. Person has not reported knocks yet.
- OTA over WiFi PASS (20 s write, 3 s reboot); net drop PASS (21.4 s back, no reboot).

## Next
1. Dances at normal speed only after the person says nothing knocked.
2. NUC: the user says when to deploy; do not touch it before.
3. Separate: `mice_nong` image is 128 bytes over the 85 % OTA-slot margin on main (check_ota on this PC; GitHub does not build it).
4. Separate: the hub USB scan can hold a serial port until replug.

## Blocked
- RS485: parked by the user (COM9 got no answer).
