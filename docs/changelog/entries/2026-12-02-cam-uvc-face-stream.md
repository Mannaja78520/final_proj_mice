---
date: 2026-12-02
kind: new
prs: -
area: hub
title: Apply DirectShow UVC controls and add opt-in two-output PC camera face stream
---
Problem: Planned UVC controls were never applied to PC webcams, and face recognition still read the 640x10 preview instead of the realtime_face mode.
Method: Added `main_python/cam_uvc.py` (`UvcControls` via DirectShow IAMCameraControl/IAMVideoProcAmp, skipping unsupported controls and documenting BRIO XU FOV 65/78/90 as a data lab stub in `config/camera_profiles.json`), plus `DualOutputBuilder` and `FaceStreamChannel` in `cam_caps.py`/`cam_relay.py` + opt-in routing in `apps/faces/look.py` (default off in `config/faces.json`) so one ffmpeg serves both preview and full-res/ROI face stream without opening the webcam twice.
