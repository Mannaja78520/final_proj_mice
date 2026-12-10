---
date: 2026-12-10
kind: fixed
prs: -
area: firmware
title: Trim embedded CSS comments and whitespace so mice_nong fits 85% OTA margin
---
Problem: mice_nong firmware.bin reached 1,671,296 bytes, 128 bytes over the 85% OTA-slot margin (1,671,168 bytes) in check_ota.
Method: Added _minify_css() in firmware/tools/gen_tables.py to strip CSS comments and extra whitespace before embedding MiceCss.h in PROGMEM.
Numbers: mice_nong firmware.bin shrank from 1,671,296 bytes to 1,652,720 bytes (18,576 bytes saved; 18,448 bytes below 85% limit).
By: 2026-12-10 18:18 gemini - Trim embedded CSS comments and whitespace so mice_nong fits 85% OTA margin
