---
date: 2026-12-17
kind: fixed
prs: -
area: tooling
title: No more cmd or PowerShell windows popping up from background helpers
---
Problem: helpers started with DETACHED_PROCESS had no console, so every program they ran opened its own window; the 3-minute watchdog also started the AI watcher with no work to do.
Method: start them with CREATE_NO_WINDOW only, start the watcher with `--if-work`, and fail QC on either pattern.
By: 2026-12-17 01:31 claude - No more cmd or PowerShell windows popping up from background helpers
