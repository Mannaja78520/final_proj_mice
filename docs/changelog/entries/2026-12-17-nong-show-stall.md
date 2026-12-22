---
date: 2026-12-17
kind: fixed
prs: -
area: nong
title: Robot no longer freezes mid-dance while reading its moves
---
Problem: music and arms froze for 0.1 to 2 seconds during a dance.
Method: the robot keeps the moves file open instead of looking it up on the memory card every few lines.
Numbers: longest freeze while music plays 265 ms before, 40-55 ms after; docs/experiments/experiment-records.md.
By: 2026-12-17 15:41 claude - Robot no longer freezes mid-dance while reading its moves
