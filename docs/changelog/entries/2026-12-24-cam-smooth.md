---
date: 2026-12-24
kind: improved
prs: -
area: camera
title: Shared PC camera runs at 30 frames a second, with 50 Hz anti-flicker
---
Problem: live view and the virtual camera looked choppy; the hub itself cut the camera to 10 frames a second.
Method: share at 30 frames a second (4K modes stay at 10) and set the camera's anti-flicker to 50 Hz.
Numbers: 720p test source, 10 to 30 new pictures a second; see docs/experiments/experiment-records.md.
By: 2026-12-24 20:38 claude - Shared PC camera runs at 30 frames a second, with 50 Hz anti-flicker
