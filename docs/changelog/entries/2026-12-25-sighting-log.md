---
date: 2026-12-25
kind: new
prs: -
area: faces
title: Who was seen at which camera, saved as folders
---
Problem: nobody could check afterwards whether the face app had named the right person.
Method: each sighting is one file in cctv/activity/camera/person, on this PC; pictures only for cameras with the keep-picture switch on. A new box on the Faces page can also copy the log to a second folder, such as a Google Drive for desktop folder (off by default, nothing is deleted).
Web skills: impeccable, break-ui, fix-layout-shift, webapp-design, agent-browser
Web proof: apps/faces/index.html#follow, 390 and 1280 px, console errors 1 per width (demo hub has no POST), clicked Save folder in a browser harness with a long Thai path, a bad folder and an empty box
Late plan: the first commit was made while the task file was still the empty template; the plan was filled in before push.
By: 2026-12-25 09:44 claude - Who was seen at which camera, saved as folders
