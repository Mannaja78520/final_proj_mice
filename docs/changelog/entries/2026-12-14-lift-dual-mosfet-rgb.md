---
date: 2026-12-14
kind: improved
prs: -
area: firmware
title: Lift: dual 3-wire MOSFET RGB panels without SD card
---
Problem: Lift used a 1-pin WS2812B strip and reserved 4 SD card pins (5, 18, 19, 23), leaving too few output pins for two 3-wire MOSFET RGB panels.
Method: Disabled SD on mice_lift (using LittleFS on internal flash for sequences) to free GPIO 18/19/23, replaced FastLED with 6-channel LEDC PWM (13/25/26 + 18/19/23), and added per-panel + sync controls in firmware and web UI.
By: 2026-12-14 19:12 gemini - Lift: dual 3-wire MOSFET RGB panels without SD card
