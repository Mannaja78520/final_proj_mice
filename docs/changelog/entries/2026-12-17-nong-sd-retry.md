---
date: 2026-12-17
kind: fixed
prs: -
area: nong
title: Big files now save to the robot's memory card reliably
---
Problem: uploading a song or other big file to the robot often failed partway.
Method: the card driver checked for the wrong error codes and never tried a rejected write again; it does now.
Numbers: 16 uploads of 64 KB to 3 MB: 9 failed before, 0 failed after; docs/experiments/experiment-records.md.
By: 2026-12-17 15:56 claude - Big files now save to the robot's memory card reliably
