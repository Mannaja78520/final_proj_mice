---
date: 2026-12-31
kind: improved
prs: -
area: faces
title: Sign-up page: new look with light and dark themes
---
Problem: the Google sign-up page looked plain and had no theme choice.
Method: new card layout, numbered steps, round photo preview and a light/dark button that is remembered; same fields and ids.
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift, animate, review-animations, frontend-design
Fix from the look review: on the Hub the shared stylesheet mixed its light colours into the dark page; the sign-up page now uses only its own colours, and the Help text no longer says two Apps Script projects.
Numbers: check_face_enroll 156 passed.
Web proof: apps/faces/enroll.html (stubbed Google calls), 390, 1280 and 1440 px, console errors 0, clicked theme, language, random name, both consents, publish choice and Send; long-text data, slow load shift 0.000.
By: 2026-12-31 11:46 claude - Sign-up page: new look with light and dark themes
