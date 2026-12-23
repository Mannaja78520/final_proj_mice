---
date: 2026-12-23
kind: new
prs: -
area: nong
title: CRASH? reads the last crash over RS485 or WiFi
---
Problem: a board crash printed only on USB, so a mounted robot could not be debugged.
Method: the new command CRASH? sends the summary of the core dump saved in flash.
Numbers: mice_nong builds; not yet run on a board.
By: 2026-12-23 21:49 claude - CRASH? reads the last crash over RS485 or WiFi
