---
date: 2026-12-24
kind: improved
prs: -
area: docs
title: Recorded the face NPU live-load measurement
---
Problem: no measured answer on whether the NPU should run live face boxes instead of the NVIDIA card.
Method: replayed one 3-face frame at 12 scans/s for 60 s on each side; details in docs/experiments/experiment-records.md.
Numbers: NVIDIA 24 W / 1.5 GB VRAM and 36 ms per reply, against idle NVIDIA 5 W and 60-68 ms on iGPU+NPU.
By: 2026-12-24 16:04 claude - Recorded the face NPU live-load measurement
