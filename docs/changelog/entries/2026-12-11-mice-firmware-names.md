---
date: 2026-12-11
kind: improved
prs: -
area: firmware
title: Firmware C++ names and the camera stream boundary use MICE
---
Problem: firmware used namespace mice/micesim and the camera stream said boundary=mice.
Method: renamed to MICE/MICEsim/MICESim.*; every stream reader (ours and Reconize) cuts frames by Content-Length or JPEG markers, so the boundary text is free (check_mice_ids). OTA upload boundaries kept as they are, so flashed boards never meet a new form.
By: 2026-12-11 05:48 claude - Firmware C++ names and the camera stream boundary use MICE
