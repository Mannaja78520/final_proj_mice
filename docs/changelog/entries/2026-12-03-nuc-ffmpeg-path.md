---
date: 2026-12-03
kind: fixed
prs: -
area: install
title: Cameras find ffmpeg after winget installs it
---
Problem: winget left ffmpeg only in its package folder; the installer reported failure and cameras could not find it.
Method: look in the package folder too, for the install step and the hub's PATH.
