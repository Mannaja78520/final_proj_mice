---
date: 2026-12-31
kind: fixed
prs: -
area: voice
title: The Voice page no longer waits about ten seconds for a face app that is switched off
---
Problem: every question about the camera waited for Windows to refuse several requests to apps that were not running.
Method: first test whether anything listens at the local address (0.3 s) before asking it.
Numbers: camera question 9.75 s -> 1.3 s with the face app and watcher off, on the owner's PC.
Fixed before: no
By: 2026-12-31 19:50 claude - The Voice page no longer waits about ten seconds for a face app that is switched off
