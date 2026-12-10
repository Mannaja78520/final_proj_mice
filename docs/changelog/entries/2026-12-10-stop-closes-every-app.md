---
date: 2026-12-10
kind: fixed
prs: -
area: hub
title: Stop MICE now closes every app, the friends' apps too
---
Problem: on the NUC, Stop left Photobooth and other apps running (their start script exits, so the hub lost them).
Method: a job object per started app, the app's own stop script, and a sweep of apps found by folder and port.
Numbers: check_hub_stop with fake apps; on the laptop Face, All-Jao and Photobooth all closed 3 s after Stop (2026-12-10).
By: 2026-12-10 15:22 claude - Stop MICE now closes every app, the friends' apps too
