---
date: 2026-12-03
kind: new
prs: -
area: tools
title: Installer adds OpenVINO and tests the NPU and iGPU for the face app
---
Problem: The face app could not use the NPU or iGPU on a new machine because OpenVINO was not installed and nothing tested the devices.
Method: The installer adds OpenVINO and runs `tools/face_ov_autotest.py` to pick the device (commit a3527467, pushed straight to main; entry added afterwards). The measured speed is not recorded yet.
