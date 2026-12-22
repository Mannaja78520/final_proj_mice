---
date: 2026-12-22
kind: fixed
prs: -
area: qc
title: Isolate fake voice helper child processes and fail QC on background thread errors
---
Problem: `check_voice_helper._check_expired_start` left fake `Process` objects (no `pid`) in global `children.CHILDREN`, causing an `AttributeError` thread traceback at worker exit while `run_check` still reported pass.
Method: Patched `vh.children.CHILDREN` to an isolated `Children()` instance inside `_check_expired_start` and wrapped `qc.run_check` with `threading.excepthook` so unhandled background-thread exceptions fail the check; added `check_qc_thread_errors`.
By: 2026-12-22 20:40 gemini - Isolate fake voice helper child processes and fail QC on background thread errors
