---
date: 2026-12-25
kind: new
prs: -
area: faces
title: Faces: see who was seen, with pictures, and fix broken face pictures in the built-in face app
---
Problem: saved sightings could only be opened as files, and face pictures in the built-in face app were broken because the hub page and the frame used two different names for this PC (the sign-in cookie was refused).
Method: a Who was seen tab on the Faces page lists the newest sightings with picture, face outline, name, time and camera (hub sign-in required); the frame now uses the same host name as the hub page when it answers.
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: side hub from this branch with made-up sightings, Playwright at 360, 768 and 1440 px: signed out shows only the sign-in line, signed in shows 4 entries and 3 pictures, long names wrap, no sideways scroll, no page errors, console errors 0. The frame host change was not tried against a real face app.
By: 2026-12-25 17:28 claude - Faces: see who was seen, with pictures, and fix broken face pictures in the built-in face app
