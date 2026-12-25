---
date: 2026-12-25
kind: fixed
prs: -
area: camera
title: Face watcher looks at the PC camera once, not twice
---
Problem: with face recognition on for the FHD Camera, the face watcher opened the same camera twice and used twice the work.
Method: when the config already lists the PC camera, the first local camera of the Hub list is not added a second time.
By: 2026-12-25 03:35 claude - found on the real laptop and fixed
