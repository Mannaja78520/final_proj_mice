---
date: 2026-12-14
kind: fixed
prs: -
area: bench
title: Wait for board reboot drop before polling PING in ota test
---
Problem: `tools/lab_tests/ota.py` polled `PING` immediately after `/api/flash` finished, catching the board 0.1 s before `ESP.restart()` and failing `slot flipped` / `rebooted exactly once`.
Method: Wait for `PING` to fail or `boots` to increment before polling for post-reboot recovery.
By: 2026-12-14 19:21 gemini - Wait for board reboot drop before polling PING in ota test
