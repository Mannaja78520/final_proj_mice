---
date: 2026-12-24
kind: fixed
prs: -
area: camera
title: Camera board live view shows in the browser after a firmware update; a removed virtual camera driver is now reported
---
Problem: the board's stream header said boundary=MICE but each part said --mice (Chrome and Edge match case); an uninstalled OBS left a virtual camera listed that no program could open, and the app called it ready.
Method: the parts use --MICE like the header; a driver counts only when its registered file exists.
By: 2026-12-24 01:06 claude - Camera board live view shows in the browser after a firmware update; a removed virtual camera driver is now reported

Late plan: this started as a one-line firmware fix and grew with the driver report, so the plan was written after the first commit.
