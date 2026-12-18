---
date: 2026-12-18
kind: improved
prs: -
area: nong
title: Upload speed and dance smoothness measured on the real robot
---
Problem: Uploads to the robot run at about 52 KB/s; it was unclear whether the SD card or WiFi was the limit.
Method: Measured upload and download with SD at 4, 10 and 20 MHz, and checked the dance poses and camera recordings for stops.
Numbers: WiFi limit is 100-135 KB/s with or without SD; SD at 10 MHz gains 10 %, 20 MHz does not mount, so nothing was shipped. No unplanned stops in 3 dances. See docs/experiments/experiment-records.md.
By: 2026-12-18 12:22 claude - Upload speed and dance smoothness measured on the real robot
