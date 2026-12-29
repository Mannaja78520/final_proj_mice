---
date: 2026-12-24
kind: fixed
prs: -
area: installer
title: Photobooth installs on a PC that has another Node, or when the installer starts from PowerShell 7
---
Problem: both Photobooth apps accept Node 24 only, but the installer kept any Node from 22.12 up; started from PowerShell 7, a friend's setup lost the command Get-FileHash.
Method: another Node on the PC now means our own Node 24 copy; programs the installer starts no longer get the module folders of PowerShell 7, and the search for the graphics card and NPU does not either.
Numbers: found by the first full install test on GitHub (2 of 4 friend apps missing); see docs/experiments/experiment-records.md.
By: 2026-12-24 16:47 claude - Photobooth installs on a PC that has another Node, or when the installer starts from PowerShell 7
