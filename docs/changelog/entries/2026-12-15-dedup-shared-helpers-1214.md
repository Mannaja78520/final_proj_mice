---
date: 2026-12-15
kind: improved
prs: -
area: tools
title: Deduplicate shared JSONC and path-expansion helpers
---
Problem: Four modules in main_python duplicated _load_jsonc (three with regex-only fallback) and three modules in tools/limitwatch duplicated home-directory ~ expansion.
Method: Centralized string-safe load_jsonc in main_python/app_modes.py (reused by photo_mode, cam_caps, cam_liveness) and expand_home in tools/limitwatch/quota.py (reused by calibration and watcher).
By: 2026-12-15 00:04 gemini - Deduplicate shared JSONC and path-expansion helpers
