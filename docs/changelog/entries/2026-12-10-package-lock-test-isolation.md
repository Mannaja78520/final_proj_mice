---
date: 2026-12-10
kind: improved
prs: -
area: installer
title: Same package versions on every PC; tests never touch real data
---
Problem: requirements.txt said >=, so a new PC could get a newer package than the tested one.
Method: requirements.lock pins tested versions, the installer installs them exactly, lockfile.py check compares a PC; a check keeps tests off real folders; apps get a Do-not-change list (empty).
By: 2026-12-10 08:40 claude - Same package versions on every PC; tests never touch real data
