---
date: 2026-12-23
kind: improved
prs: -
area: faces
title: Faces app standalone/integrated camera sharing fallback and versioned /health
---
Problem: apps/faces needed to work cleanly without the Hub or Camera app, share a physical camera via main_python/camera_share.py with a 4-language busy notice, and expose versioned /health without circular calls.
Method: Added CameraFrameSource in apps/faces/look.py, wired apps/faces/service.py /health and startup to main_python/camera_share.py, documented standalone/shared mode in 4-language Help, and added qc/checks/check_faces_standalone.py.
Web skills: none - Help HTML prose only (no app UI, CSS, layout, or JS changed; verified with check_app_help and check_help_drift).
By: 2026-12-23 00:40 gemini - Faces app standalone/integrated camera sharing fallback and versioned /health
