---
date: 2026-12-02
kind: new
prs: -
area: faces
title: Opt-in staged multi-camera face pipeline across RTX, iGPU and NPU (16 cams at det 320, 8 at det 640)
---
Problem: One face pipeline sustains 4 cameras at det 320 (2 at 640) and two parallel lanes top out at 8 (4 at 640).
Method: Added opt-in staged multi-camera pipeline (`apps/faces/ov_pipeline.py`, `config/face_openvino.json`) with separate detect/align/embed/match queues, multi-device worker pools, OpenVINO THROUGHPUT async requests, batched CUDA embedding, newest-frame-wins camera slots, and per-PC bench/router (`tools/face_ov_pipeline_bench.py`).
Numbers: Sustains 16 cams at det 320 (157 fps, p50 29 ms, p95 151 ms, 0.2% drop) and 8 cams at det 640 (79 fps, p50 42 ms, p95 71 ms, 0.0% drop) — 2x the 2-lane spread and 4x single pipeline (docs/experiments/experiment-records.md).
