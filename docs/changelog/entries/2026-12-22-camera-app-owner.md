---
date: 2026-12-22
kind: improved
prs: -
area: camera
title: Move camera capture, relay, and stream handler into apps/camera
---
Problem: Camera capture (cam_sources.py), shared relay (cam_relay.py), and MJPEG/JPEG streaming lived inside main_python/ instead of apps/camera/.
Method: Moved cam_sources.py and cam_relay.py into apps/camera/, extracted CameraStreamService into apps/camera/cam_stream.py, and kept /api/dev/cam.stream, /api/dev/cam.jpg, --alone camera, and MiceHub.exe working via thin hub delegation.
By: 2026-12-22 05:20 gemini - Move camera capture, relay, and stream handler into apps/camera
