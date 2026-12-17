---
date: 2026-12-17
kind: fixed
prs: -
area: voice
title: Voice and faces: stuck Start button and small save bugs fixed
---
Problem: the faces Start button stayed disabled when the Hub did not answer, and the voice list was never re-read after one failure.
Method: reset the button in finally, retry the voice list, unique temp file for key saves, close a log handle.
By: 2026-12-17 10:55 claude - Voice and faces: stuck Start button and small save bugs fixed
