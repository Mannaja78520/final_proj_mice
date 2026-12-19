---
date: 2026-12-19
kind: fixed
prs: -
area: nong
title: Nong: listing a big SD folder can no longer freeze the robot
---
Problem: GET /api/files?dir=/moves on a folder with hundreds of files froze nong #67 (WiFi and RS485 silent, power cycle needed).
Method: the listing reads name and size in one FatFs pass (was one path search per file, O(n squared)) and returns a bounded page (files, bytes, time, entries); X-More/X-Next or offset/limit fetch the rest.
Numbers: host test only (7 cases); not measured on a robot yet.
By: 2026-12-19 18:21 claude - Nong: listing a big SD folder can no longer freeze the robot
