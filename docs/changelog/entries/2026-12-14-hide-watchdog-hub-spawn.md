---
date: 2026-12-14
kind: fixed
prs: -
area: tools
title: Hide console window when watchdog launches Hub
---
Problem: `tools/rc_watchdog.ps1` launched Hub (`MiceHub.exe` / `python`) with `Start-Process -WindowStyle Hidden`, which still flashed a console window on Windows startup.
Method: Replaced `Start-Process` with `System.Diagnostics.ProcessStartInfo` (`UseShellExecute = $false`, `CreateNoWindow = $true`).
By: 2026-12-14 18:58 gemini - Hide console window when watchdog launches Hub
