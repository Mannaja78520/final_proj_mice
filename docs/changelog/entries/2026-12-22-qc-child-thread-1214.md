---
date: 2026-12-22
kind: fixed
prs: -
area: qc
title: Fail QC on unhandled background-thread exceptions
---
Problem: Unhandled exceptions inside background threads during a QC check only printed to stderr and `run_check` still reported pass (seen during `check_voice_helper` fake child cleanup before `origin/main` isolated `children.CHILDREN`).
Method: Wrapped `qc.run_check` with a thread-safe `threading.excepthook` (ignoring `SystemExit`) so unhandled background-thread exceptions fail the check with thread name and traceback, and added `check_qc_thread_errors`. Kept `origin/main`'s `children.CHILDREN` isolation in `check_voice_helper.py`.
By: 2026-12-22 20:40 gemini - Fail QC on unhandled background-thread exceptions
