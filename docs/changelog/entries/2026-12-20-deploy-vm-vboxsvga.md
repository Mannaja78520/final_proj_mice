---
date: 2026-12-20
kind: fixed
prs: -
area: tools
title: Deploy test: use vboxsvga on Windows 11 clones to stop display-idle freeze
---
Problem: Windows 11 test VM clones using the Linux `vmsvga` graphics controller froze at display idle (~5 min), causing `VBoxManage guestcontrol` to fail with `Error starting guest session (current status is: starting)`.
Method: Set `--graphicscontroller vboxsvga` on every throwaway clone in `tools/deploy_vm/vbox.py`, raise the `take_rights()` completion check timeout from 60s to 120s in `tools/deploy_vm/guest.py`, and assert `vboxsvga` in `qc/checks/check_deploy_qc.py`.
By: 2026-12-20 22:16 gemini - Deploy test: use vboxsvga on Windows 11 clones to stop display-idle freeze
