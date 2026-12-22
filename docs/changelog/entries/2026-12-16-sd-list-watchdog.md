---
date: 2026-12-16
kind: fixed
prs: -
area: firmware
title: Prevent ESP32 watchdog reset when listing large or fragmented SD folders
---
Problem: Calling GET /api/files?dir=/moves or FILES /moves on real nong #67 stalled >12 s without yielding, tripping the ESP32 Task Watchdog (reset=WATCHDOG) and blocking RS485 replies.
Method: Yield with vTaskDelay(1) every >=20 ms inside SDStore::listJson, reserve output buffer without per-entry temporary Strings, and cap entry/byte count (512 entries / 16 KB).
Numbers: Observed >12.13 s stall + WATCHDOG reboot before; regression check added in qc/checks/check_no_data_loss.py (docs/experiments/experiment-records.md 2026-12-16).
By: 2026-12-16 17:04 gemini - Prevent ESP32 watchdog reset when listing large or fragmented SD folders
