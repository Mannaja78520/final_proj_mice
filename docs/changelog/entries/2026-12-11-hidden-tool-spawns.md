---
date: 2026-12-11
kind: fixed
prs: -
area: tools
title: AI tools start programs without a window
---
Problem: AI tools could still open a terminal window when started from a program with no console.
Method: every captured program start asks Windows for no window; a check scans for it.
By: 2026-12-11 01:38 claude - AI tools start programs without a window
