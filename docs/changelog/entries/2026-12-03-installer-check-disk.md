---
date: 2026-12-03
kind: fixed
prs: -
area: tools
title: The installer QC check no longer depends on how much disk the PC running it has free
---
Problem: check_installer failed on a PC with 24.8 GB free on C: because the Intel kind of PC needs about 26 GB and the check asked the real drive; the 26 GB estimate itself is the installer's honest figure.
Method: the fresh-install runs use a fake roomy drive; the too-small-disk case still stops (it asks for 10**9 GB).
