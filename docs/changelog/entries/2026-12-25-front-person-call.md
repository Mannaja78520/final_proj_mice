---
date: 2026-12-25
kind: improved
prs: -
area: faces
title: The robot calls only the person in front; a stranger is asked to register, in voice and on the TV page
---
Problem: everybody a camera saw could be greeted by name, so nobody could tell who was being called.
Method: one face is called, the biggest one close enough and near the middle (switch and two sizes on the Reconize page); a stranger there gets the stranger words and no name; a logged-in TV page shows the words. Also fixed: what our own camera saw was never handed to the greeting.
By: 2026-12-25 13:41 claude - The robot calls only the person in front; a stranger is asked to register, in voice and on the TV page

Cross-app reason: who is called is decided by the face app and then used by the voice app, the TV page and the hub's speaking queue.
Part of `face-front-call`.

Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: Reconize page "What the rig says" card and TV page with the spoken words, 390 and 1280 px by tools/web_look.py, reviewed by another AI (docs/changelog/looks/face-front-1225.json); console errors 0 in all 20 pictures.
