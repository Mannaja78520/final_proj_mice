---
date: 2026-12-23
kind: improved
prs: -
area: voice
title: Voice app standalone/integrated camera sharing fallback and versioned /health
---
Problem: apps/voice needed to work cleanly without the Hub or Camera app, share a physical camera via main_python/camera_share.py with a 4-language busy notice, and expose versioned /health without circular calls.
Method: Added camera_access and camera_share integration in apps/voice/face_link.py, wired apps/voice/service.py /health, /camera, and peer lifecycle to main_python/camera_share.py, documented standalone/shared mode in 4-language Help, and added qc/checks/check_voice_standalone.py.
Web skills: none - Help HTML prose only (no app UI, CSS, layout, or JS changed; verified with check_app_help and check_help_drift).
By: 2026-12-23 00:44 gemini - Voice app standalone/integrated camera sharing fallback and versioned /health
