---
date: 2026-12-14
kind: fixed
prs: -
area: tooling
title: Hide leftover terminal spawns in watchdog and QC ensure
---
Problem: `rc_watchdog.ps1` started `ai_watch.py` via `Start-Process python -WindowStyle Hidden` and `rc_watchdog_install.ps1` `-Script` tasks ran `powershell.exe` directly, flashing console windows; killed `check_pc_assistant_ensure.py` runs could also leave `MiceEnsureQC*` tasks behind.
Method: Use `ProcessStartInfo` with `CreateNoWindow = $true` in `rc_watchdog.ps1`, wrap `-Script` scheduled tasks with `pythonw.exe` + `CREATE_NO_WINDOW` in `rc_watchdog_install.ps1`, and sweep dead-PID `MiceEnsureQC*` tasks in `check_pc_assistant_ensure.py`.
By: 2026-12-14 17:29 gemini - Hide leftover terminal spawns in watchdog and QC ensure
