---
date: 2027-01-01
kind: new
prs: -
area: hub
title: A map of the system: what links to what, and what a change affects
---
Problem: no single place showed which app uses which, what a change can affect, or what to check when an app does not open.
Method: tools/system_map.py reads the app manifests, partner configs and "/api/..." calls into apps/room/map.json; Command room > System map shows it (technical parts behind "Show technical details"); tools/systems.py which now prints the apps a file affects; check_system_map fails when the map is stale.
Web skills: webapp-design, agent-browser, mice-web-check
Web proof: /app/room/map.html on the QC hub, headless Edge, 1280 and 390 px, Thai, technical details off and on, console errors 0, no sideways scroll
UI impact: new page and one new button in Command room
By: 2027-01-01 18:18 claude - A map of the system: what links to what, and what a change affects
