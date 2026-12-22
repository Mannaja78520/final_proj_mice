---
date: 2026-12-17
kind: fixed
prs: -
area: installer
title: Updates and installs survive a failed download or write
---
Problem: a failed Hub update could leave no MiceHub.exe, Update MICE.bat lost the portable git, and a resumed download could be corrupt.
Method: write the new exe first and roll back, add portable git to PATH, resume with If-Range and restart on 416.
By: 2026-12-17 10:33 claude - Updates and installs survive a failed download or write
