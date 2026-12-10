---
date: 2026-12-10
kind: improved
prs: -
area: tools
title: Smaller one-file app; optional start-at-logon for an always-on PC
---
Problem: the one-file build packed 5 GB of model runtimes; the keep-running check cannot stay on over a restart.
Method: the spec excludes the runtimes; a per-PC switch (off by default) adds a logon start and opens the Claude app.
Numbers: exe 2.9 GB package -> 37 MB; docs/experiments/experiment-records.md (2026-12-10).
By: 2026-12-10 16:41 claude - Smaller one-file app; optional start-at-logon for an always-on PC
