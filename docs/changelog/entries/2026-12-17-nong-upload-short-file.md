---
date: 2026-12-17
kind: fixed
prs: -
area: firmware
title: A file upload that did not fully reach the SD card now says so instead of looking finished
---
Problem: About 1 in 8 uploads to the robot lost the end of the file, and the robot still said OK.
Method: After the upload closes, the robot compares the size on the card with what arrived and answers 500 if they differ.
Numbers: Before: 4 of 30 uploads stored short. After: 0 of 30 stored short (2 answered 500). Robot #67, 512 KB files.
By: 2026-12-17 12:17 claude - A file upload that did not fully reach the SD card now says so instead of looking finished
