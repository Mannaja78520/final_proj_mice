---
name: old-nong-firmware-sd
description: Old nong firmware 1.0.0: SD card traps that reboot the board or cut a file short
metadata:
  type: project
---

Measured 2026-12-11 on a robot with firmware 1.0.0 (task watchdog 5 s, slow SD card):
- Listing a big folder reboots it (about 435 files in /moves). Check single files with /api/download.
- A 30 KB move file reboots it. Split a dance into chained files of 2 to 10 KB.
- An upload can answer OK with a cut file. Compare size or content after every upload.

**Why:** newer firmware is only on a robot after the user agreed to flash it.
**How to apply:** ask the board for its firmware version first; the limits are for 1.0.0.
