---
date: 2026-12-14
kind: fixed
prs: -
area: agents
title: Run MICE PC Assistant Watchdog via pythonw CREATE_NO_WINDOW
---
Problem: Launching powershell.exe via wscript.exe in MICE PC Assistant Watchdog flashed a brief PowerShell console window every 3 minutes on Windows 11.
Method: Updated tools/rc_watchdog_install.ps1 to prefer pythonw.exe with CREATE_NO_WINDOW (0x08000000) when available, falling back to wscript.exe rc_watchdog_run.vbs, and added a check in qc/checks/check_rc_watchdog.py.
By: 2026-12-14 13:18 gemini - Run MICE PC Assistant Watchdog via pythonw CREATE_NO_WINDOW
