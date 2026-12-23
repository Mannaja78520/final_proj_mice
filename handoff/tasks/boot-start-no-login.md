# Start MICE at power-on without anyone signing in

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation: project-thread-boot-start
Lease-until: 2026-12-24 01:09 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 00:24 +0700
Branch: claude/boot-start
Last commit: -
Plan: -

## Goal
After a reboot or power cut the NUC (and later customer PCs) must serve MICE without anyone signing in to Windows.

## Requirements and decisions
- 2026-12-23 (project thread, user): run it in the background like a service at power-on; test everything that can be tested.
- 2026-12-23 (project thread, user): NUC work only 00:00-08:00 Thai time and it must stay usable for customers.
- 2026-12-23 (coordinator): build it in the installer, test on the laptop first, never reboot or shut down the NUC without the user's word, check cameras and GPU in the no-sign-in mode before promising them.
- Choice made: a scheduled task (power-on + sign-in triggers, S4U sign-in type, no stored password), not a Windows service. Opt-in `--boot-start` until the probe shows what works there.
- Open: if camera or speaker fails in the hidden session, choose between a handover at sign-in and automatic sign-in plus lock.

## Doing now
Installer option `--boot-start`, uninstall of an elevated task, `tools/boot_probe.py`, VM level `boot`. Next: the VM reboot test.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 353ac938

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/installer/steps.py` | boot trigger + S4U when --boot-start | pending | quick QC, see Done | uncommitted |
| `tools/installer/context.py` | boot_start option | pending | quick QC, see Done | uncommitted |
| `tools/install_MICE.py` | --boot-start flag | pending | quick QC, see Done | uncommitted |
| `config/install_text.json` | two messages | pending | quick QC, see Done | uncommitted |
| `uninstall.ps1` | remove elevated task | pending | quick QC, see Done | uncommitted |
| `qc/checks/check_installer.py` | boot script assertions | pending | quick QC, see Done | uncommitted |
| `tools/boot_probe.py` | new probe | pending | quick QC, see Done | uncommitted |
| `tools/deploy_vm/guest.ps1` | nosignin phase | pending | quick QC, see Done | uncommitted |
| `tools/deploy_vm/guest.py` | boot_without_signin | pending | quick QC, see Done | uncommitted |
| `tools/deploy_vm/session.py` | bootcheck step | pending | quick QC, see Done | uncommitted |
| `config/deploy_qc.json` | level boot | pending | quick QC, see Done | uncommitted |
| `qc/checks/check_deploy_qc.py` | fake answers + two failure cases | pending | quick QC, see Done | uncommitted |
| `docs/systems.json` | own boot_probe | pending | quick QC, see Done | uncommitted |
| `docs/systems/installer.md` | generated | pending | quick QC, see Done | uncommitted |
| `docs/CHANGELOG.md` | generated | pending | quick QC, see Done | uncommitted |
| `docs/changelog/entries/2026-12-23-boot-start.md` | new entry | pending | quick QC, see Done | uncommitted |
| `handoff/tasks/boot-start-no-login.md` | this task | pending | quick QC, see Done | uncommitted |

## Facts found
- tools/installer/steps.py `Autostart`: the only auto-start; was sign-in only.
- apps/voice starts Ollama itself on demand (config/voice_providers.json `autoStart`), so no second boot task for it. Untested at power-on.
- main_python/hub_speak.py plays speech with winsound: may be silent with nobody signed in.
- apps/camera/virtual_cam.py needs a virtual camera driver: untested at power-on.
- A PC also needs BIOS "restore power after power loss" to come back after a power cut.

## Done
- Quick QC on this PC: installer checks pass. 2 firmware crashes (no firmware built here) and the rc_watchdog 60 s timeout are outside this change.
- Signed-in probe on the laptop: 3 cameras opened (frames black), OpenVINO sees CPU, iGPU, RTX 5070 Ti, NPU; 1 speaker, 1 microphone.

## Next
1. `python tools/deploy_qc.py run --level boot --ref claude/boot-start`
2. `python tools/boot_probe.py --as-boot` (the user approves the Windows prompt).
3. NUC, 00:00-08:00 only, no reboot without the user's word.

## Blocked
- NUC: no way in from here yet.
