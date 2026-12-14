---
date: 2026-12-14
kind: fixed
prs: 502
area: studio
title: Video page: a removed network device stays removed
---
Problem: opening the allowed-device list and pressing Remove at once could bring the device back, because an older list answer arrived last (Full QC failed at random).
Method: only the newest list answer is drawn; the QC check also waits and checks the device stays gone.
By: 2026-12-14 05:37 claude - Video page: a removed network device stays removed
