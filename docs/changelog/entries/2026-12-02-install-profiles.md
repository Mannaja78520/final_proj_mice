---
date: 2026-12-02
kind: new
prs: -
area: installer
title: Choose your kind of PC when installing, plus a step-by-step install guide
---
Problem: one all-in-one install path was hard to follow for a newcomer and installed the same way on every PC.
Method: the installer now asks which kind of PC this is (NVIDIA, AMD, Intel with no separate card, processor only), suggests the one it detects, and installs only what that kind needs. Each kind also has its own one-line command. AMD is marked as not tested on real hardware. The Help page has a step-by-step guide in four languages.
