---
date: 2026-12-03
kind: improved
prs: -
area: install
title: A new install goes to C:\MICE\MICE_system; running the installer again renames an older one
---
Problem: the install folder was written Mice, not the brand MICE.
Method: new installs use C:\MICE\MICE_system; install.ps1 renames an older one through a temporary name.
