---
date: 2026-12-17
kind: new
prs: -
area: firmware
title: Robot file transfers can continue after a dropped connection
---

## Problem
A file sent to a robot had to start again from zero when the WiFi dropped or the SD card missed a write, and a stopped download could not continue.

## Method
New `/api/resume` endpoint takes the file in pieces from a byte offset and puts it in place only when every byte is on the card. `/api/download` answers `Range` requests (206) with a real Content-Length.

## Numbers
On nong #67, 1 MB files: upload cut twice mid-piece and download cut at 400 KB both finished with matching SHA-1. 12 more uploads, all intact, including ones where the board answered `409` and the client continued.
By: 2026-12-17 14:42 claude - firmware resume endpoints
