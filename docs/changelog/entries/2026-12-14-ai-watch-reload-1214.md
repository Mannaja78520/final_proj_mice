---
date: 2026-12-14
kind: fixed
prs: -
area: agents
title: Auto-reload AI Watch when code changes and guard watchdog start
---
Problem: Long-lived ai_watch processes kept running stale in-memory code across main updates (dispatching already-merged PRs), and rc_watchdog.ps1 spawned python ai_watch.py start every 3 minutes even when ai_watch was already running or stopped via .local/ai_watch/stop.
Method: Added code_mtimes()/code_changed() auto-reload via os.execv in tools/ai_watch.py, guarded rc_watchdog.ps1 against .local/ai_watch/stop and a live watcher.pid, and added unit tests in qc/checks/check_ai_watch.py.
By: 2026-12-14 12:45 gemini - Auto-reload AI Watch when code changes and guard watchdog start
