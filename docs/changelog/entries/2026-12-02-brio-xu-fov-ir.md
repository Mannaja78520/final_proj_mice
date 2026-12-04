---
date: 2026-12-02
kind: new
prs: -
area: faces
title: BRIO: field of view 65/78/90 works without the Logitech app, IR frames readable, 1080p face stream
---
Problem: The BRIO field of view (90/78/65 degrees) needed the Logitech app, its IR camera gave no frames, and the face stream had no sensible default size.
Method: `main_python/cam_xu.py` sends the Logitech extension-unit command directly (table in `config/camera_profiles.json` `xuControls`, set + read back); the IR reader now returns the lit frame of the strobing emitter (`grab_lit`); `face_stream` job = 1080p30 MJPEG when the camera has it, else 1280x720.
Numbers: real BRIO, face width at 1080p 192 / 239 / 314 px at 90 / 78 / 65 deg; IR 340x340 lit frame every second frame; 1080p30 MJPEG costs 2.6 % CPU (`docs/experiments/2026-12-02_camera_caps.md`).
