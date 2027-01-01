---
date: 2027-01-01
kind: new
prs: -
area: hub
title: A map of the system: what links to what, and what a change affects
---
Problem: no single place showed which app uses which, what a change can affect, or what to check when an app does not open.
Method: tools/system_map.py reads the app manifests, partner configs and "/api/..." calls into apps/room/map.json; Command room > System map shows it (technical parts behind "Show technical details"); tools/systems.py which now prints the apps a file affects; check_system_map fails when the map is stale.
Late plan: the task plan was written after the first commit because the work began as a small page and grew.
Web skills: webapp-design, agent-browser, mice-web-check, impeccable, break-ui, fix-layout-shift, frontend-design
Web proof: /app/room/map.html on the QC hub, headless Edge, 1280 and 390 px, Thai, technical details off and on, console errors 0, no sideways scroll; worst-case, empty and failed map data at 390 and 1440 px with a slow answer: no sideways scroll, layout shift at most 0.03
UI impact: new page and one new button in Command room
By: 2027-01-01 18:18 claude - A map of the system: what links to what, and what a change affects
