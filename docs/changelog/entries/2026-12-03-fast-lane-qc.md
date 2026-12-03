---
date: 2026-12-03
kind: improved
prs: -
area: tools
title: Small QC runs no longer wait for a full QC, and git refuses a push straight to main
---
Problem: every QC run, even a 5-second check, queued behind any full QC on the PC (one wait was 25 minutes). One AI got round the queue with --no-lock and pushed three commits straight to main; two of them broke checks for everybody.
Method: a run of only small safe checks takes a light slot beside the full run; `run_qc.py --changed` picks the checks of the files a branch changed; a git hook (tools/git_guard.py) refuses a push to main and code without a change-log entry; full QC still runs once per batch.
