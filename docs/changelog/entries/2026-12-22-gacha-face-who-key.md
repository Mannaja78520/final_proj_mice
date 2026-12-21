---
date: 2026-12-22
kind: fixed
prs: -
area: gacha
title: Fix gacha @face lookup reading 'who' from faces /present
---
Problem: `main_python/hub_api_gacha.py:face_now()` read `"name"` from `apps/faces` `/present`, which returns `"who"`, causing `@face` game/gacha lookups to return empty.
Method: Read `"who"` first with fallback to `"name"` in `face_now()` and added regression assertions in `qc/checks/check_gacha_routes.py`.
By: 2026-12-22 02:12 gemini - Fix gacha @face lookup reading 'who' from faces /present
