---
date: 2026-12-31
kind: new
prs: -
area: camera
title: Show who is using each camera when clicking In use right now
---
Problem: The Cameras page only showed a numeric count ("In use right now: N") with no way to see which screens or features were using a camera.
Method: Track named active viewers with backward-compatible join(who, detail)/leave(token) in cam_relay.py, cam_web.py, cam_stream.py, and virtual_cam.py; expose viewerList inside /api/cameras via cam_sources.py; make the count a toggleable panel in apps/camera/app.js with Escape close, refresh-on-open, error fallback, HTML escaping, tabular-nums, 4-language strings, Help parity, and qc/checks/check_camera_viewers.py.
By: 2026-12-31 18:51 gemini - Show who is using each camera when clicking In use right now

Web skills: webapp-design, impeccable, break-ui, agent-browser, fix-layout-shift
Web proof: /app/camera/, 390 and 1280 px, console errors 0, demo data only: opened .viewer-toggle (3 viewers, one very long name with a raw HTML tag, shown escaped), closed it with Escape, opened the second card (0 viewers); no sideways overflow
