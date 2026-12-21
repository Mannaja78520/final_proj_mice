---
date: 2026-12-21
kind: fixed
prs: -
area: tools
title: The VM install test wakes a frozen test PC with pause and resume
---
Problem: the test PC froze 4 minutes after start and still took key presses, so the key nudge did not wake it.
Method: pause and resume the test PC after every third failed attempt to open a session.
Numbers: run 11 stopped after 18 minutes; see docs/experiments/experiment-records.md.
By: 2026-12-21 20:01 claude - The VM install test wakes a frozen test PC with pause and resume
