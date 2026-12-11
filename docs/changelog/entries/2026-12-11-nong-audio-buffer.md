---
date: 2026-12-11
kind: fixed
prs: -
area: nong
title: The robot speaker keeps more sound in reserve so moves and web requests do not cut it
---
Problem: the speaker had only about 23 ms of sound buffered, so a busy loop cut the song.
Method: 48 I2S DMA buffers instead of 8 (about 140 ms, 24 KB more RAM).
Numbers: build only so far; not yet heard on a robot.
By: 2026-12-11 19:10 claude - The robot speaker keeps more sound in reserve so moves and web requests do not cut it
