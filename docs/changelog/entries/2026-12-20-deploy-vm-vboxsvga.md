---
date: 2026-12-20
kind: fixed
prs: -
area: tools
title: Deploy test: fix Windows 11 VM freezes (vboxsvga + NEM Shift keepalive)
---
Problem: Windows 11 test VM clones under VirtualBox 7.2 NEM (`WinHvPlatform.dll`) froze solid (taskbar clock stopped, vCPU spinning at 100%, `guestcontrol` stuck on `Error starting guest session (current status is: starting)`) until a keyboard interrupt arrived.
Method: Set `--graphicscontroller vboxsvga` on throwaway clones in `tools/deploy_vm/vbox.py`, send a harmless PS/2 Shift tap (`2a aa`) on guest-session retries and phase/boot polls plus a `controlvm reset` fallback after 5 min in `reboot()` in `tools/deploy_vm/guest.py`, include the configured `network` shortcut (`Fix MICE network.lnk`) in `tools/deploy_vm/guest.ps1`, and assert them in `qc/checks/check_deploy_qc.py`.
By: 2026-12-20 23:20 gemini - Deploy test: fix Windows 11 VM freezes (vboxsvga + NEM Shift keepalive)
