---
date: 2026-12-17
kind: fixed
prs: -
area: gacha
title: Prize machine: blocked games stay blocked, smaller screen bugs fixed
---
Problem: a disabled game source could still dispense and two new machines got the same id.
Method: check the source before a game win, unique ids, key boxes by machine id, check HTTP status.
By: 2026-12-17 10:42 claude - Prize machine: blocked games stay blocked, smaller screen bugs fixed
