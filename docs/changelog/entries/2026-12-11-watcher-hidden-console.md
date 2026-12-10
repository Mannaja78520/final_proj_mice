---
date: 2026-12-11
kind: fixed
prs: -
area: tools
title: The AI watcher no longer opens terminal windows
---
Problem: the background watcher had no console, so each program it ran opened a window.
Method: start it with one hidden console that its programs share.
By: 2026-12-11 01:08 claude - The AI watcher no longer opens terminal windows
