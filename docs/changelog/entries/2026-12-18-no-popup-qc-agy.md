---
date: 2026-12-18
kind: fixed
prs: -
area: tooling
title: No more Python or agy windows popping up while checks and AI helpers run
---
Problem: check_polite used PowerShell Start-Process without -WindowStyle Hidden, and agy's background updater re-ran agy with no console.
Method: hide that Start-Process, set AGY_CLI_DISABLE_AUTO_UPDATE where MICE starts agy, and make check_no_window catch both.
Numbers: 3 runs of check_polite after the fix opened 0 windows; 5 runs of agy usage started 0 updater processes.
By: 2026-12-18 00:30 claude - No more Python or agy windows popping up while checks and AI helpers run
