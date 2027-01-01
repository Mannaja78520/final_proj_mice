---
date: 2027-01-01
kind: fixed
prs: -
area: camera
title: Measured H.264 for slow camera viewers
---
Problem: a slow viewer gets a small, soft camera picture or very few frames.
Method: measured H.264 on the GPU against fitted MJPEG before building it; no product code changed yet.
Numbers: 2 Mbit, whole picture moving: H.264 qsv 30 fps SSIM 0.91, fitted MJPEG 16 fps 0.71; docs/experiments/experiment-records.md.
Fixed before: no
By: 2027-01-01 21:50 claude - Measured H.264 for slow camera viewers
