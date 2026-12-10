---
date: 2026-12-11
kind: new
prs: -
area: tools
title: Add per-AI quota-to-tokens calibration collector, watcher updates, and board summary
---
Problem: Quota percent alone did not show how many tokens each AI burns per 1% of its window.
Method: Added `QuotaCalibrator` in `tools/limitwatch/calibration.py` (`config/ai_calibration.default.json`), updated on `Watcher.tick()`, and shown per AI on `board`.
By: 2026-12-11 00:38 gemini - Add per-AI quota-to-tokens calibration collector, watcher updates, and board summary
