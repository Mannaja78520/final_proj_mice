---
date: 2026-12-25
kind: fixed
prs: -
area: gacha
title: Gacha: a quick second press waits, an unreachable machine says so, no false jam
---
Problem: pressing again while the drum turned was refused (8 s wait, a turn takes about 9 s); a machine off WiFi read as "no machine holds it"; quick presses logged jams that did not happen.
Method: wait 15 s, own message for an unreachable machine, remember every finished turn seen.
By: 2026-12-25 16:41 claude - Gacha: a quick second press waits, an unreachable machine says so, no false jam
