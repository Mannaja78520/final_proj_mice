---
date: 2026-12-17
kind: fixed
prs: -
area: studio
title: Studio: smoothing follows limit changes, a 0 ms delay can be saved
---
Problem: changing speed or clearance limits kept old cached smoothing, and typing 0 in Rig setup was ignored.
Method: add the limits to the cache key and accept 0 as a value.
By: 2026-12-17 11:07 claude - Studio: smoothing follows limit changes, a 0 ms delay can be saved
