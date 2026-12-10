---
date: 2026-12-10
kind: fixed
prs: -
area: hub
title: Stop MICE now closes every app, the friends' apps too
---
Problem: on the NUC, Stop left Photobooth and other apps running (their start script exits, so the hub lost them).
Method: a job object per started app, the app's own stop script, and a sweep of apps found by folder and port.
Numbers: tested against fake apps only (check_hub_stop); not yet run against the real Photobooth.
By: 2026-12-10 15:22 claude - Stop MICE now closes every app, the friends' apps too
