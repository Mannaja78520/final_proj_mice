---
date: 2026-12-10
kind: improved
prs: -
area: hub
title: Saved language, theme and display choices move to MICE names
---
Problem: browser settings were saved under mice.lang, mice_theme and other lowercase names.
Method: pages save under MICE names; mice.js copies old keys once and first-paint scripts read the new key, else the old one (check_mice_keys).
By: 2026-12-10 22:54 claude - Saved language, theme and display choices move to MICE names
