---
date: 2027-01-01
kind: improved
prs: -
area: camera
title: Virtual camera needs about half the CPU per frame when OpenCV is on the PC
---
Problem: decoding and resizing each picture was the biggest cost while a program watched.
Method: decode and resize with OpenCV on one thread when the PC has it; Pillow otherwise.
Numbers: 1080p source 24-26 ms to 10-12 ms CPU a frame; see docs/experiments/experiment-records.md.
By: 2027-01-01 00:24 claude - Virtual camera needs about half the CPU per frame when OpenCV is on the PC
