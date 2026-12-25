---
date: 2026-12-25
kind: fixed
prs: -
area: hub
title: Play screen: a booth without its TV port no longer shows a blank page
---
Problem: the play screen framed the booth's TV port even when nothing listened there.
Method: the hub says whether that port answers; without it the page shows the booth itself.
By: 2026-12-25 16:50 claude - Play screen: a booth without its TV port no longer shows a blank page
Web skills: none - one condition in MICE-ui.js picks which booth page is framed; no layout, style or text change.
