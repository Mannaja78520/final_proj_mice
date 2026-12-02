---
date: 2026-12-02
kind: new
prs: -
area: faces
title: Offline measurement tool for higher-resolution face crops (1280/1920 vs 640) on small and far faces
---
Problem: small or far faces in 640-wide hub camera frames lose detail (especially after MJPEG -q:v 6 compression) before the 112x112 face crop is taken.
Method: added tools/face_hires_test.py to test detecting at 320/640 while cropping the aligned 112x112 face from matched 640, 1280, or 1920 frames on CUDA and OpenVINO GPU.0+NPU (offline stills only; shipped camera defaults unchanged).
Numbers: under MJPEG -q:v 6 (125 people, det 640), cropping from 1280x720 lifts 12 px identity from 4.8% to 66.4% (+61.6 pp) and 16 px from 58.4% to 85.6% (+27.2 pp) with ~0 ms extra warp time and 18.4 KB/frame; full tables in docs/experiments/experiment-records.md "Face on the NPU".
