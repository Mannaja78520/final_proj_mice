---
date: 2026-12-09
kind: improved
prs: -
area: hub
title: Each app keeps its own language files
---
Problem: all translations sat in four shared files, so an app could not carry its own words.
Method: apps/<id>/lang/<code>.json per app, laid over the shared pack by the page address (main_python/lang_packs.py). Photobooth left out.
By: 2026-12-09 13:13 claude - Each app keeps its own language files
By: 2026-12-09 13:35 claude - added a translator CSV export/import
By: 2026-12-09 13:50 claude - kept app tile names in the shared pack after full QC
