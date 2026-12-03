---
date: 2026-12-03
kind: improved
prs: -
area: tools
title: Installer auto-provisions Reconize robot-hub, verifies all components post-install, and supports local watchdog permission override
---
Problem: Fresh installs left Reconize -> MICE (8769) at HTTP 401 without a `robot-hub` machine user, declared success without verifying Hub pages or voice/face bridges, and required editing tracked `config/rc_watchdog.json` for asking-permission mode.
Method: Added config-driven `machineUser` provisioning in `FriendApps`, added non-optional `verify` step (`tools/installer/verify.py`), and added `.local/rc_watchdog.local.json` merge in `tools/rc_watchdog.ps1`.
