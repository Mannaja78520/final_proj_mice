---
date: 2026-12-02
kind: new
prs: -
area: faces
title: Guided camera lab runner, generic lab menu, and MICE Lab Test launcher
---
Problem: Running real-camera range, anti-spoof, and lighting tests in the lab required hours of manual setup and CLI flags.
Method: Added config-driven guided runner (tools/cam_lab.py + config/cam_lab.json) with preflight, 1-15 m mode/ROI/FOV sweep, liveness/IR spoof, lighting/UVC, resume, and reports/charts; added generic lab menu (tools/lab_menu.py + config/lab_tests.json), MICE Lab Test.bat launcher, optional Desktop shortcut entry, 4-language Help, and check_cam_lab QC.
Numbers: check_cam_lab 31/31 pass (sabotage 5/5 caught), check_cam_uvc XU sabotage 2/2 caught (simulated fakes).
