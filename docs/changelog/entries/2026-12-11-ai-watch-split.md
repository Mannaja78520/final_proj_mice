---
date: 2026-12-11
kind: improved
prs: -
area: tools
title: AI Watch splits long work and hands off by how fast quota burns
---
Problem: long work stayed in one long session, and the hand-off used a fixed percent that ignored how fast quota burns.
Method: `handoff.py split` plans once and runs each part alone; hand-off when time left at the measured rate is short; free `claude -p /usage`; dead jobs restart in seconds; a job that never moves is stopped after 8 minutes; send wrappers no longer come from the task branch.
By: 2026-12-11 14:51 claude - AI Watch splits long work and hands off by how fast quota burns
