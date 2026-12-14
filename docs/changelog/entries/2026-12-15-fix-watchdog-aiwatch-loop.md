---
date: 2026-12-15
kind: fixed
prs: -
area: tools
title: Stop rc_watchdog from respawning ai_watch every 3 minutes when idle
---
Problem: rc_watchdog.ps1 checked .local/ai_watch/watcher.pid instead of _out/ai_watch/watcher.pid and launched ai_watch.py whenever stale handoff/tasks/*.md files had non-empty Doing now, causing an infinite 3-minute start/auto-stop respawn loop with background console flashes.
Method: Check both _out/ai_watch/watcher.pid and .local/ai_watch/watcher.pid in rc_watchdog.ps1, gate ai_watch startup on ActiveAiWork (live future Lease-until, Queue: auto, or pending/running ai_watch jobs), and set ProcessWindowStyle::Hidden.
By: 2026-12-15 01:40 gemini - Stop rc_watchdog from respawning ai_watch every 3 minutes when idle
