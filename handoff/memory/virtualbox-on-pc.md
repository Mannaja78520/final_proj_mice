---
name: virtualbox-on-pc
description: VirtualBox is on the PC (not on PATH); 4 Linux/Android-TV VMs, no Windows VM
metadata:
  type: project
---

Oracle VirtualBox is installed at `C:\Program Files\Oracle\VirtualBox\VBoxManage.exe` (not on PATH; call it by full path). VMs on the PC (checked 2026-12-03 with `VBoxManage list vms`): ursimmmm, ubuntu_install_22.04, ubuntu-ext-disk, tv-sim (Linux / Android TV simulator). There is NO Windows VM yet; installer tests for Windows need a real PC or a new VM.
