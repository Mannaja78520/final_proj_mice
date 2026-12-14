---
date: 2026-12-14
kind: improved
prs: -
area: tools
title: Prefer pythonw for background ai_watch launch in rc_watchdog
---
Problem: rc_watchdog.ps1 launched ai_watch.py via console `python` instead of `pythonw.exe`.
Method: Prefer `pythonw.exe` when available alongside `CreateNoWindow = $true`.
By: 2026-12-14 19:34 gemini - Prefer pythonw for background ai_watch launch in rc_watchdog
