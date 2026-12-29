---
date: 2026-12-25
kind: new
prs: -
area: camera
title: Camera: a Mirror switch per camera that flips the picture at the source
---
Problem: the camera picture could not be flipped left-right.
Method: a per-camera Mirror switch, off by default, applied at the camera source, so live view, face boxes, recognition, saved pictures and the virtual camera all get the same flipped picture. USB and added cameras only; login needed.
Numbers: same 126-person data copy, simulated camera shots, not mirrored vs mirrored: right person 374/375 vs 375/375, mean score 0.865 vs 0.848, wrong match at 0.65 or higher 0 vs 0. One stored photo per person, no real camera.
Web skills: webapp-design, agent-browser, break-ui, fix-layout-shift, impeccable
Web proof: tools/web_look.py on the watch page, camera list and help pages at 390 and 1280 wide, console errors 0, record in docs/changelog/looks/camera-mirror.json
By: 2026-12-25 19:05 claude - Camera: a Mirror switch per camera that flips the picture at the source
Late plan: the plan section was written after the code, the task file was first committed with the change itself.
Also fixed: changing how a camera is mounted (turn) did not ask for the login; now turn and mirror both do.
