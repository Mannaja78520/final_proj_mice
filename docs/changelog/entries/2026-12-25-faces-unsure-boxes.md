---
date: 2026-12-25
kind: fixed
prs: -
area: faces
title: Faces: the sighting log skips unsure boxes that have no name, such as the back of a head
---
Problem: the sighting log held pictures whose box was the back of a head, logged as unknown and even as engaged.
Method: an unnamed face below 0.65 detector confidence is skipped (config/partners.json minSure); no unknown record on the spot where a name was written in the last 10 s. Engaged still means stayed in view, not looked at the camera.
Numbers: saved pictures of one room camera: back of a head 0.50-0.61, usable faces 0.71-0.90 (about 30 pictures).
Late plan: the task file was written after the first commit of this branch, which began as a chat fix.
By: 2026-12-25 17:46 claude - Faces: the sighting log skips unsure boxes that have no name, such as the back of a head
