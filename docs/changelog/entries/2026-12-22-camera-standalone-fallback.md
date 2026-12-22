---
date: 2026-12-22
kind: new
prs: -
area: camera
title: Add shared camera_share module and versioned camera standalone/integrated health
---
Problem: Standalone camera, faces, and voice apps needed a single shared camera-ownership fallback with a 4-language busy notice and versioned health endpoint.
Method: Added main_python/camera_share.py wrapping peers.py, wired apps/camera/cam_sources.py and GET /api/cameras/health, documented standalone/shared mode in 4-language Help, and added qc/checks/check_camera_standalone.py.
Web skills: none - Help HTML prose only (no app UI, CSS, layout, or JS changed; verified with check_app_help and check_help_drift).
By: 2026-12-22 21:51 gemini - Add shared camera_share module and versioned camera standalone/integrated health
