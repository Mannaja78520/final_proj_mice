---
date: 2027-01-01
kind: improved
prs: -
area: hub
title: Dances start sooner: the pose smoothing is about three times faster
---
Problem: The pose smoothing and the grey-bar search ran their sample loops in plain Python.
Method: numpy (C loops) does the same maths; the plain loops stay for a PC without numpy.
Numbers: 120 poses x 8 joints 211 ms to 68 ms; grey-bar search at 1080p 1.45 ms to 0.13 ms (the whole check 8.5 ms, mostly JPEG decode) (docs/experiments/experiment-records.md).
By: 2027-01-01 21:43 claude - Dances start sooner: the pose smoothing is about three times faster
