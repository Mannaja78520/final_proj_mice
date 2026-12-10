---
date: 2026-12-10
kind: new
prs: -
area: hub
title: Pick the language once and every app follows
---
Problem: Each app kept its own language pick, so an app run alone did not follow the hub.
Method: The picker sends its pick to /api/lang (one file in the peers folder); a page that loads adopts a newer pick. Each app keeps its own picker.
By: 2026-12-10 09:14 claude - Pick the language once and every app follows
