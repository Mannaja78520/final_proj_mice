---
date: 2026-12-23
kind: improved
prs: -
area: tools
title: AI Watch pings less and status is shorter
---
Problem: AI Watch pinged every AI each 5 minutes, even when a limit reset was days away, and status listed 60+ finished goals.
Method: wait for a known reset (one backstop ping every 6 hours), ping available AIs every 30 minutes, hide finished goals unless status --all.
By: 2026-12-23 05:09 claude - AI Watch pings less and status is shorter
