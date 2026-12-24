---
date: 2026-12-24
kind: fixed
prs: -
area: firmware
title: A broken step in a sequence is skipped instead of restarting the robot
---
Problem: the YAML library throws on text it cannot load; nothing caught it, so the board restarted mid-show (lab, 2026-12-23).
Method: all firmware YAML reading goes through core/YamlSafe.h, which turns the throw into a skipped step or an error reply.
Late plan: urgent lab crash, the fix and its emulator proof were written before the task file.
Numbers: emulated ESP32, one broken step: before = abort and reboot, after = step skipped, board keeps running.
By: 2026-12-24 13:21 claude - A broken step in a sequence is skipped instead of restarting the robot
