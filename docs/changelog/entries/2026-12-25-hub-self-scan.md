---
date: 2026-12-25
kind: fixed
prs: -
area: hub
title: The Hub no longer fills its log with 404 lines from checking itself for boards
---
Problem: the sweep asked this PC's own addresses; port 80 redirects to the hub, which has no /api/status.
Method: the module sweep skips this PC's own addresses, like the hub sweep already did.
By: 2026-12-25 09:42 claude - The Hub no longer fills its log with 404 lines from checking itself for boards
