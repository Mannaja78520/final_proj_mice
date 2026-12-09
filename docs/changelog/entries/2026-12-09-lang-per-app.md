---
date: 2026-12-09
kind: improved
prs: -
area: hub
title: Each app keeps its own language files
---
Problem: all translations sat in four shared files, so an app could not carry its own words.
Method: apps/<id>/lang/<code>.json per app, laid over the shared pack by the page address (main_python/lang_packs.py). Photobooth left out.
Numbers: (optional) measured before/after; link docs/experiments/.
By: 2026-12-09 13:13 claude - Each app keeps its own language files
