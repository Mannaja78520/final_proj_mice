---
date: 2026-12-25
kind: new
prs: -
area: faces
title: Face pictures from the event cameras are not kept unless an admin switches it on per camera (Faces page)
---
Problem: the face app kept pictures on /api/look, so the camera sender stopped after one frame.
Method: MICE sends keep=false unless an admin ticks that camera; the answer must still say kept: false.
By: 2026-12-25 06:57 claude - Face pictures from the event cameras are not kept unless an admin switches it on per camera (Faces page)
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/faces/ follow tab, 390 and 1280 px, console errors 0, opened the tab and read the switches (long, emoji, right-to-left and zero camera names; layout shift 0.015 at most; no slow-network video)
Late plan: the keep switch was added after the picker commit, when the test with the real sender showed the camera stopped after one picture.
