---
date: 2026-12-02
kind: new
prs: -
area: faces
title: Face recognition can run on the Intel NPU / built-in GPU, chosen per PC only where it measured as accurate
---
Problem: face recognition ran on the NVIDIA GPU (or the CPU) only, taking VRAM and cores from the Voice and the language model.
Method: tools/face_ov_bench.py auto measures each PC once under load; apps/faces/ov_session.py then runs detection and embedding on the NPU / built-in GPU only if the people found stay the same and the time under load is not worse. Off unless the friend's engine sets MICE_FACE_OV.
Numbers: docs/experiments/experiment-records.md "Face on the NPU".
