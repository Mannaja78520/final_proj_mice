---
date: 2026-12-23
kind: new
prs: -
area: installer
title: Option to start MICE at power-on without signing in
---
Problem: after a reboot or power cut MICE stayed off until someone signed in to Windows.
Method: installer option `--boot-start` adds a power-on trigger (no password stored); `python tools/boot_probe.py --as-boot` shows what a PC can use in that mode.
By: 2026-12-23 23:47 claude - Option to start MICE at power-on without signing in
