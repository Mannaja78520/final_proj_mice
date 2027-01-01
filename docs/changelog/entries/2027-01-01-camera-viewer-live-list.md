---
date: 2027-01-01
kind: fixed
prs: -
area: camera
title: Camera: the open viewer list stays current and forgets addresses after logout
---
Problem: the open viewer list went stale and could keep viewer addresses after logout.
Method: one refresh at a time every 3 seconds; answers asked before logout are stripped.
Fixed before: #783 - list did not refresh and kept addresses after logout
By: 2027-01-01 12:29 claude - Camera: the open viewer list stays current and forgets addresses after logout

Fixes from the late review of PR 783. The open list of who uses a camera refreshes every 3 seconds. Logging out, or a failed refresh, removes viewer addresses from the page. Leaving a camera twice no longer removes another viewer, and a virtual-camera start error no longer leaves a viewer behind.

Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/camera/, 390 and 1280 px, console errors 0, demo data: opened the list, saw it refresh, logged out, failed refresh, 180-letter name without sideways scroll
