---
date: 2026-12-23
kind: fixed
prs: -
area: qc
title: AI Watch stop check checks clean exit instead of wall-clock time
---
Problem: Under heavy PC load, the stop check failed on `took < 15` even though `ai_watch` stopped cleanly (product allows `stop_wait_seconds` = 20).
Method: Removed the 15 s wall-clock limit and asserted `off.returncode == 0`, `AI Watch: OFF`, process not alive, and `WATCHER STOP pid=<pid>` in `status --events 50`.
By: 2026-12-23 19:40 gemini - AI Watch stop check checks clean exit instead of wall-clock time
