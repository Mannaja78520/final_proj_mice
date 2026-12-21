---
date: 2026-12-22
kind: new
prs: -
area: camera
title: Add virtual camera device output to apps/camera with optional installer add-on
---
Problem: MICE shared cameras could only be viewed via HTTP MJPEG links and could not be selected directly as a camera device in Discord, Zoom, Teams, or OBS without running OBS.
Method: Added apps/camera/virtual_cam.py (pyvirtualcam reading from the shared cam_relay, default OFF, UnityCapture/OBS on Windows and v4l2loopback on Linux), GET/POST /api/cameras/virtual, toggle + missing-driver notice in apps/camera UI with 4-language Help/i18n, and optional installer add-on with clean uninstall in uninstall.ps1.
Web skills: webapp-design, agent-browser
By: 2026-12-22 05:43 gemini - Add virtual camera device output to apps/camera with optional installer add-on
