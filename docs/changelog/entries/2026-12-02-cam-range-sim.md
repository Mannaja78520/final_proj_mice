---
date: 2026-12-02
kind: new
prs: -
area: faces
title: Simulated camera face detection and identification range sweep
---
Problem: Without a person standing at measured distances or an attached BRIO, we could not quantify max face-recognition range across resolutions, FOVs, det sizes, and 2x2 ROI tiling.
Method: Added data-driven `tools/cam_range_sim.py` + `config/cam_range_sim.json` (pinhole face-width formula in `docs/ref_data.js`, reusing `apps/faces/ov_session.py` + `config/face_openvino.json`), plus fake-detector QC check `qc/checks/check_cam_range_sim.py`.
Numbers: Simulated (`ov:GPU.0+ov:NPU`, 10 faces / 126 gallery, 0 wrong): 78 deg `320 off` caps at 2.0 m across 720p/1080p/4K (p95 ~21 ms); `640 off` hits 6.0 m (p95 ~38 ms); `640 2x2` reaches 8/10/12 m (720p/1080p/4K) and 15 m at 4K 65 deg (`docs/experiments/2026-12-02_camera_caps.md`).
