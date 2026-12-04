---
date: 2026-12-02
kind: new
prs: -
area: faces
title: IR plus colour real person check
---
Problem: A phone photo or printout held in front of a colour camera can look like a real face.
Method: Added `main_python/cam_liveness.py` (`LivenessChecker`) and `config/liveness.json` (all apps default `off`; selectable `off`/`always`/`enroll`) to link IR and colour faces via auto-learned per-camera affine calibration and reject dark screens, flat prints, and misaligned faces; cameras without IR return `unknown`.
Numbers: Simulated fake-IR QC `check_cam_liveness` 44/44 passed and `tools/sabotage.py` caught 6/6 regressions (no real-hardware spoofing measurement yet).
