---
date: 2026-12-24
kind: new
prs: -
area: install
title: A booth PC opens the guest screen by itself after a restart
---
Problem: after a Windows restart the hub came back but no page opened.
Method: sign-in opens the guest page (config/install.json autostart.openPath, or install_mice.py --open-path); a power-on install adds a Startup shortcut for it.
By: 2026-12-24 23:14 claude - A booth PC opens the guest screen by itself after a restart

Late plan: written after the code, on the NUC, when the PR checks asked for it.
