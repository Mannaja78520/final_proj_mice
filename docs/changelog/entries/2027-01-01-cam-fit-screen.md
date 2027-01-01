---
date: 2027-01-01
kind: improved
prs: -
area: camera
title: Live view fits itself to a slow screen
---
Problem: A slow screen or weak WiFi was sent the full picture, so it showed old pictures at a few per second.
Method: The Hub times each send and gives that one screen a smaller picture; programs keep the original.
Numbers: See docs/experiments/experiment-records.md (2027-01-01).
By: 2027-01-01 12:47 claude - Live view fits itself to a slow screen

Part of `live-view-slow-devices`.
Cross-app reason: the camera and voice live views read the same hub stream, so the new parameter lands in both at once.
Web skills: none - only a stream URL parameter and one Help sentence changed, with no layout or style change.
