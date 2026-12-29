---
date: 2026-12-24
kind: new
prs: -
area: camera
title: Camera page shows who the face app sees
---
Problem: the Cameras page did not say who was in front of a camera.
Method: the card shows how many people the face app sees now, in total, registered and unregistered; names and codenames only after log in.
By: 2026-12-24 23:10 claude - Camera page shows who the face app sees
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift.
Web proof: Playwright on the camera page at 360, 390, 768 and 1440 px with a 40-person list and a 60-letter name: no sideways scroll, names scroll in a 4.5em box, no new layout shift compared with the page before this change (the line sits below every button); pictures reviewed by another AI in docs/changelog/looks.
Web proof: /app/camera/, 390 and 1280 px, console errors 1 (a 401 from ticking the face switch while logged out, expected), clicked Look again and Recognise faces.
Late plan: the first code commit was made after a usage limit stop, before the task file's Goal and Doing now were filled in; they were written before the PR.
