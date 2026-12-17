---
date: 2026-12-17
kind: fixed
prs: -
area: nong
title: Nong servo torque figures corrected in the URDF notes
---
Problem: the URDF notes gave the waist servo as 33.4 N·m and the shoulder servo as 3.6 N·m, about ten times the rated torque.
Method: wrote the catalogue stall torque of each servo with its voltage and source. The URDF file and simulator limits are unchanged.
Numbers: waist 3.21-3.45 N·m, shoulder 0.29-0.34 N·m, elbow 0.18-0.22 N·m.
By: 2026-12-17 14:20 claude - Nong servo torque figures corrected in the URDF notes
