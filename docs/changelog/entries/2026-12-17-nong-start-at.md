---
date: 2026-12-17
kind: new
prs: -
area: nong
title: A module can start a command at a later time
---
Problem: on a slow or far network, the moment a show starts depends on when the command happens to arrive.
Method: `IN <ms> <command>` makes the board wait on its own clock; STOP and MOVE STOP cancel what is waiting.
Numbers: on nong #67, asked 3000 / 5000 / 8000 ms, seen at 3275 / 5169 / 8197 ms (HTTP polling included).
By: 2026-12-17 14:54 claude - A module can start a command at a later time
