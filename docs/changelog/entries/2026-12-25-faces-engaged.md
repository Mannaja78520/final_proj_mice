---
date: 2026-12-25
kind: new
prs: -
area: faces
title: Faces: mark who stops to look in the sighting log, per camera
---
Problem: somebody walking past a camera was logged the same as somebody who stopped to look.
Method: per camera choose everyone, everyone plus a second file ending _engaged (default), or only those; seconds (start 3) and closeness adjustable on the Faces page.
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/faces/#follow from this branch with made-up data, agent-browser at 390 px: chose Only who stops to look, typed 5 seconds, both saved and the page showed Saved., page width 390, console errors 0. Playwright at 360, 768 and 1440 px with a long Thai camera name: it wraps, no sideways scroll. The block appears only after camera data arrives, below the other content.
Late plan: the task file was written after the first commit, because the change looked small until the four language files and Help copies were counted.
By: 2026-12-25 13:30 claude - Faces: mark who stops to look in the sighting log, per camera
