---
date: 2026-12-24
kind: improved
prs: -
area: tools
title: PC assistant watchdog check is much faster
---
Problem: the watchdog asked Windows for network connections once per Claude process, about 3 s each, so one check took up to 112 s on a busy PC and a QC check timed out.
Method: one connection query for all processes, then count by process id.
Numbers: -Status 112 s before, 8 s after (20 claude.exe processes, 2026-12-24).
By: 2026-12-24 00:59 claude - PC assistant watchdog check is much faster
