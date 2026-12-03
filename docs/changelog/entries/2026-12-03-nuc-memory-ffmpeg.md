---
date: 2026-12-03
kind: fixed
prs: -
area: install
title: The hub no longer restarts while all apps are running; the installer adds ffmpeg for cameras
---
Problem: on a 16 GB NUC the hub was restarted (closing every app) when voice, Ollama and friend apps passed 4096 MB; cameras showed no picture without ffmpeg.
Method: the memory limit rises to 75% of the PC's RAM; a new install step adds ffmpeg.
Numbers: normal use measured 6171-8368 MB on 2026-12-03.
