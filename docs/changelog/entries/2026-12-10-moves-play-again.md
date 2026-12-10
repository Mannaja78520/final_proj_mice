---
date: 2026-12-10
kind: fixed
prs: -
area: motion
title: Dance files play on the robot again
---
Problem: on the nong robot every dance file ended at once. The board answered OK but nothing moved.
Method: the board now reads each step as one item, not as a one-item list (the YAML library dropped lists).
Numbers: real robot 2026-12-10: wait step ran over 3 s, pose step moved the hand 90.5 to 100, both dances played (bench-check 3.8 s, LhongMarePing 95 s).
By: 2026-12-10 16:30 claude - Dance files play on the robot again
