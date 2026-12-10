---
date: 2026-12-04
kind: improved
prs: 355
area: qc
title: The full QC runs on GitHub in about 4 minutes and no longer needs the PC
---
Problem: one full QC took 15 to 42 minutes on the PC, and every pull request waited in one queue.
Method: the suite is cut into 8 Linux parts and 1 Windows part that run at the same time; a pull request is merged only when all are green.
Numbers: 210 s wall with the firmware build cached, 555 s when the firmware changed (docs/experiments/experiment-records.md, 2026-12-04).
