# Start MICE at power-on without anyone signing in

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation: project-thread-boot-start
Lease-until: 2026-12-24 07:03 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 06:18 +0700
Branch: claude/boot-start
Last commit: 34cbcb50
Plan: -

## Goal
After a reboot or power cut the NUC (and later customer PCs) must serve MICE without anyone signing in to Windows.

## Requirements and decisions
- 2026-12-23 (project thread, user): run it in the background like a service at power-on; test everything that can be tested.
- 2026-12-23 (project thread, user): NUC work only 00:00-08:00 Thai time and it must stay usable for customers.
- 2026-12-23 (coordinator): build it in the installer, test on the laptop first, never reboot or shut down the NUC without the user's word, check cameras and GPU in the no-sign-in mode before promising them.
- Choice made: a scheduled task (power-on + sign-in triggers, S4U sign-in type, no stored password), not a Windows service. Opt-in `--boot-start` until the probe shows what works there.
- Open: if camera or speaker fails in the hidden session, choose between a handover at sign-in and automatic sign-in plus lock.

- 2026-12-23T17:52 (project thread, user): finish all of it, keep going on your own, test everything.

## Doing now
Fixing review findings; VM level `boot` running on 30d6338f, rerun on the fixed commit afterwards.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4215ae9b

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/deploy_qc.json` | level boot | modified | quick QC, see Done | 5c3053aa |
| `config/install_text.json` | two messages | modified | quick QC, see Done | 5c3053aa |
| `docs/CHANGELOG.md` | generated | modified | quick QC, see Done | 5c3053aa |
| `docs/changelog/entries/2026-12-23-boot-start.md` | new entry | added | quick QC, see Done | 5c3053aa |
| `docs/experiments/experiment-records.md` | - | modified | not run | 5d1f3ce8 |
| `docs/systems.json` | own boot_probe | modified | quick QC, see Done | 5c3053aa |
| `docs/systems/installer.md` | generated | modified | quick QC, see Done | 5c3053aa |
| `qc/checks/check_deploy_qc.py` | fake answers + two failure cases | modified | quick QC, see Done | 5c3053aa |
| `qc/checks/check_installer.py` | boot script assertions | modified | quick QC, see Done | 5c3053aa |
| `tools/boot_probe.py` | new probe | added | quick QC, see Done | f49b6350 |
| `tools/deploy_vm/guest.ps1` | nosignin phase | modified | quick QC, see Done | 7b46efaa |
| `tools/deploy_vm/guest.py` | boot_without_signin | modified | quick QC, see Done | 27614fbc |
| `tools/deploy_vm/session.py` | bootcheck step | modified | quick QC, see Done | 5c3053aa |
| `tools/install_MICE.py` | --boot-start flag | modified | quick QC, see Done | 5c3053aa |
| `tools/installer/context.py` | boot_start option | modified | quick QC, see Done | 5c3053aa |
| `tools/installer/firewall.py` | - | modified | not run | 7b46efaa |
| `tools/installer/steps.py` | boot trigger + S4U when --boot-start | modified | quick QC, see Done | 5c3053aa |
| `uninstall.ps1` | remove elevated task | modified | quick QC, see Done | 7b46efaa |

## Facts found
- tools/installer/steps.py `Autostart`: the only auto-start; was sign-in only.
- apps/voice starts Ollama itself on demand (config/voice_providers.json `autoStart`), so no second boot task for it. Untested at power-on.
- main_python/hub_speak.py plays speech with winsound: may be silent with nobody signed in.
- apps/camera/virtual_cam.py needs a virtual camera driver: untested at power-on.
- A PC also needs BIOS "restore power after power loss" to come back after a power cut.

## Done
- 2026-12-24 01:40 VM level `boot` on 30d6338f FAILED: install and check ok, bootcheck: 'The test PC did not restart back to the desktop after the no-sign-in look'. The VM froze many times on this busy PC; cause not checked. Files: _out/deploy_qc/20261224-003824_boot_cpu. Not rerun on f21bfd77.
- 2026-12-24 01:35 Black camera root cause shown: apps/faces/service.py has watched FHD Camera through the hub since 22:01, so the hub's ffmpeg holds it (since 21:54). Same second: hub frame mean 133; direct DSHOW open 30 frames all 0; MSMF open cannot grab (error -1072875772). The probe now also reads each camera through the hub (cameras_via_hub).
- 2026-12-24 01:35 NUC `--as-boot` passed (NUC thread): S4U task, session 0, CPU+iGPU+NPU, dshow 0 opens 640x480 (shop lights off), 1 microphone, 0 speakers, no CUDA. --boot-start install and reboot on the NUC not tested.
- 2026-12-24 01:17 Correction: the laptop's black frames were NOT darkness. The running hub's ffmpeg held 'FHD Camera'; a frame read through the hub (/api/dev/cam.jpg) was bright (1280x720, mean 114). The probe now marks a black frame as maybe in use. Earlier probes opened virtual cameras too (phone/tablet), so their sizes are not the laptop camera's.
- 2026-12-24 01:24 Quick QC after review fixes: 3500 passed, 1 failed (rc_watchdog -StopSession -DryRun over 60 s; 85 s by hand with a VM and 3 other QC runs on this PC; file not touched here).
- 2026-12-24 Review: Codex at usage limit until 2026-12-27; Gemini reviewed and found 4 issues, all fixed (curly quotes in the elevated uninstall command, restart race in the VM look, unquoted -File path in the admin window, probe task user).
- 2026-12-24 Path with spaces confirmed on PS 5.1: unquoted -ArgumentList path does not run, quoted path runs.
- 2026-12-24 `boot_probe.py --sound`, signed in: loopback hears the tone, laptop microphone does not (signal present; likely the microphone removes the PC's own sound, not proven).
- 2026-12-24 `boot_probe.py --as-boot` run by the user on the laptop: same devices as signed in; camera frames nearly black in both.
- Quick QC on this PC: installer checks pass. 2 firmware crashes (no firmware built here) and the rc_watchdog 60 s timeout are outside this change.
- Signed-in probe on the laptop: 3 cameras opened (frames black), OpenVINO sees CPU, iGPU, RTX 5070 Ti, NPU; 1 speaker, 1 microphone.

## Next
1. VM level `boot` green on the latest commit.
2. `python tools/boot_probe.py --as-boot --sound` (the user clicks Yes): is the tone on the loopback in session 0?
3. NUC, 00:00-08:00 only, no reboot without the user's word.

## NUC install, waiting for a person at the screen (2026-12-25)
- The user is at home, not at the lab (relayed 2026-12-25 00:34). Do not raise the admin prompt until the user says they are at the NUC screen.
- Scripts are on the NUC only, in `_backup/nuc-boot-1225/` under the folder that holds the MICE checkout: `boot-start.ps1` (MICE Hub and APOE Photobooth), `undo.ps1`, XML copies of both tasks.
- Run (one Yes on the NUC screen), from that folder: `Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File "boot-start.ps1"'`. Use the full path of the file, the elevated window does not keep the folder.
- Result: `boot-start.log` says `OK` or holds the error; installer output is in `installer.log`.
- Undo: run `undo.ps1` the same way.
- Then the person presses Restart (never an AI). Check without signing in: hub, `/guest/`, booth `/api/health`, and the camera picture. Camera in a no-sign-in start is untested on the NUC; if it fails, run the undo.
- A Claude session on the NUC may not come back until someone signs in.

## Blocked
- NUC as-boot probe: someone has to click Allow on the NUC.

- 2026-12-24 05:10: VM run 2 did not start. VirtualBox refuses the base VM ("already locked"); no VM running, old VBox processes from earlier runs hang. Next: after they are ended, `python tools/deploy_qc.py run --level boot --profile cpu --ref claude/boot-start --wait`.

- 2026-12-24 06:13: VM level boot PASS on 74bcc47c (hub answered with no user and 0 desktops; uninstall and leftovers clean). Next: final review, mark PR 638 ready. NUC install/reboot waits for the user.
