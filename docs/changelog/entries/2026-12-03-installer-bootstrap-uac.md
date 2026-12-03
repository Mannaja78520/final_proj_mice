---
date: 2026-12-03
kind: improved
prs: -
area: tools
title: Installer asks for admin once, adds the VC++ runtime, warms up TLS, and stops a silent step that hangs
---
Problem: A fresh install asked for administrator rights several times, missed the Visual C++ runtime, and could stall silently on a slow download.
Method: One admin prompt at the start, the runtime is installed, the connection is warmed up first, and a silent step now times out with a message. Also adds `uninstall.ps1` (commit 78d251ec, pushed straight to main; entry added afterwards).
