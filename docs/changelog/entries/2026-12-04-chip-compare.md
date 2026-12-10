---
date: 2026-12-04
kind: new
prs: -
area: app-faces
title: Every chip of the laptop and the NUC compared: speed, memory and accuracy on the same faces
---
Method: One command (`docs/experiments/2026-12-03_nuc/run_all.py`) runs every model on every chip, every detect and recognise pair on the same 126 people, and writes the report with charts.
Numbers: Faces, mean a picture: NUC iGPU+NPU 10.1 ms against 147.0 as it was; laptop iGPU+NPU 12.2 ms against 14.4 on the RTX. All pairs named 126 of 126 right (docs/experiments/2026-12-03_nuc/report.md).
By: 2026-12-04 02:09 claude - the scripts and the NUC runs, on the NUC
By: 2026-12-04 06:55 claude - the laptop runs, on the laptop
By: 2026-12-04 09:16 claude - speech on the RTX and the speech apps together, on the laptop
