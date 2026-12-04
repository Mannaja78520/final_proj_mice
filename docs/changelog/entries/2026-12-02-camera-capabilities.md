---
date: 2026-12-02
kind: new
prs: -
area: hub
title: Probe PC webcam capabilities once and pick the best mode from config
---
Problem: Every PC webcam opened with default DirectShow settings, ignoring higher resolution, frame rate, MJPEG, and optional UVC/ROI features on better cameras.
Method: Added `main_python/cam_caps.py` (`CamCaps`) and `config/camera_profiles.json` to probe `ffmpeg -list_options` once per camera (keyed by name + USB id), pick the best mode per job, skip absent features silently, and wire chosen input flags into `main_python/cam_relay.py` and `config/faces.json` with fallback to the baseline command.
