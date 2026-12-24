---
date: 2026-12-24
kind: improved
prs: -
area: tools
title: The install test prints a progress line every 5 minutes
---
Problem: A long install step printed nothing for 30+ minutes, so a slow download looked like a stopped test.
Method: While a step runs, one line about every 5 minutes: step, minutes so far, disk file growth (read only, no guest session).
By: 2026-12-24 07:27 claude - The install test prints a progress line every 5 minutes
