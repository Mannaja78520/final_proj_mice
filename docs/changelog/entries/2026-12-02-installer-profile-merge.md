---
date: 2026-12-02
kind: fixed
prs: -
area: installer
title: Installer reads the hardware thread's profile file without breaking the suggestion
---
Problem: the hardware thread's profile file uses its own match words (any, integrated, none); merged over ours, every PC would have suggested the processor-only kind.
Method: the installer takes runtimes, packages, drivers and size from that file but keeps its own detection match.
