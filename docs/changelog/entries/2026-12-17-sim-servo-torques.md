---
date: 2026-12-17
kind: fixed
prs: -
area: nong
title: Nong sim uses the servos' real stall torques
---
Problem: the shoulder and waist stall torques in the Nong sim and URDF were about 10 times too high.
Method: datasheet values at 4.8 V; the old table stays selectable (`servo.torqueTable`) so older runs reproduce.
Numbers: before/after on five sequences in docs/experiments/experiment-records.md.
By: 2026-12-17 15:03 claude - Nong sim uses the servos' real stall torques
