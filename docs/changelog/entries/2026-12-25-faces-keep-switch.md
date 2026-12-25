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
