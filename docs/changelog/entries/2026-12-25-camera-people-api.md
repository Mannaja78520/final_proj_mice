---
date: 2026-12-25
kind: new
prs: -
area: camera
title: Hub can say who the face app sees at one camera
---
Problem: the Cameras page had no way to ask who was in front of one camera.
Method: GET /api/cameras/people gives counts to everyone and names with codenames after log in; no picture is sent a second time.
By: 2026-12-25 03:00 claude - hub answer for the camera page; the page follows in the next change
Late plan: the code was first written on claude/cam-people and split into this branch with its task file; the plan review is in that task file.
