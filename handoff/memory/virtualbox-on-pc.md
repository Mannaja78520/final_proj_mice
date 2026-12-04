---
name: virtualbox-on-pc
description: VirtualBox is on the PC (not on PATH); clean Windows 11 VM mice-win11-test for the on-demand deploy test
metadata:
  type: project
---

Oracle VirtualBox is installed at `C:\Program Files\Oracle\VirtualBox\VBoxManage.exe` (not on PATH; call it by full path). VMs (checked 2026-12-03): ursimmmm, ubuntu_install_22.04, ubuntu-ext-disk, tv-sim (Linux / Android TV), and `mice-win11-test` (Windows 11, in D:\VMs, made by Gemini). Its snapshot `clean-win11` is the base of `tools/deploy_qc.py` (docs/deploy_test.md): never start, change or delete that VM or snapshot, work in a linked clone. The deploy test runs only when the user asks.
