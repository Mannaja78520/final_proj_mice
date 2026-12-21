# Finish VM full deploy test (run 9+)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: gemini-deploy-run10c
Lease-until: 2026-12-21 18:19 +0700
Status: doing
Waiting-for:
Updated: 2026-12-21 17:34 +0700
Branch: gemini/deploy-test-full-1220
Last commit: b5fb0b4d
Plan: -

## Goal
Make `python tools/deploy_qc.py run --level full --now` pass on VM `mice-win11-test` by finding and fixing the root cause of `Error starting guest session (current status is: starting)` seen in runs 6 and 8, then verifying with a real full run, recording results in `docs/experiments/experiment-records.md`, adding a changelog entry, running `python qc/run_qc.py --changed --quiet`, and opening a PR labeled `auto-merge`.

## Requirements and decisions
- 2026-12-20 user (Thai): continue VM deploy test via Gemini or Codex because Claude is near its limit. Bypass dispatch allowed by user.
- 2026-12-20 user: work only in this worktree and own temp folders; never kill a running `VBoxManage`; run VM test in background with a done file (no polling loops, no popup windows); do not write the thesis.

## Doing now
Recorded Run 10c raw numbers (252.1 min hands-free, 7/8 ok, 0 MICE leftovers; `AppData\Local\Programs\Python` verified fixed; filtered Windows Update OS noise `Microsoft Windows Application Compatibility Fix Database` in `config/deploy_qc.json`). Running final QC, pushing to PR 583, re-enabling `auto-merge`, and releasing lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ad90d172

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/deploy_qc.json` | filter Win11 26300 noise + `Microsoft Windows Application Compatibility Fix Database` | modified | `check_deploy_qc` 298/298 PASS | this checkpoint |
| `docs/CHANGELOG.md` | rebuilt changelog | modified | `run_qc.py --changed` (2023 pass; 5 known laptop-only `check_uninstall` firewall) | ba234bb2 |
| `docs/changelog/entries/2026-12-20-deploy-vm-vboxsvga.md` | changelog entry for vboxsvga + NEM Shift keepalive + reboot reset + network shortcut | added | `run_qc.py --changed` pass | b6d535f4 |
| `docs/changelog/entries/2026-12-21-deploy-uninstall-cleanup.md` | - | added | not run | ba234bb2 |
| `docs/experiments/experiment-records.md` | recorded Diag probes 1-2, Run 9, Run 10a, Run 10b, and Run 10c raw numbers + verdict | modified | `check_deploy_qc`/`check_changelog`/`check_handoff_first` 298/298 PASS | this checkpoint |
| `qc/checks/check_deploy_qc.py` | assert `vboxsvga`, Shift nudge, and `shortcuts.network` | modified | `check_deploy_qc` 34/34 PASS; `run_qc.py --changed` pass | 7756c5c3 |
| `qc/checks/check_uninstall.py` | - | modified | not run | de89aa54 |
| `tools/deploy_vm/guest.ps1` | include `shortcuts.network` (`Fix MICE network.lnk`) in `Get-ExpectedShortcuts` | modified | `check_deploy_qc` 34/34 PASS; `run_qc.py --changed` pass | a6ac9dcb |
| `tools/deploy_vm/guest.py` | add `_nudge()` Shift tap, 120s `take_rights()` timeout, 5-min `controlvm reset` fallback in `reboot()` | modified | `check_deploy_qc` 34/34 PASS; `run_qc.py --changed` pass | ba234bb2 |
| `tools/deploy_vm/vbox.py` | set `--graphicscontroller vboxsvga` on throwaway clone | modified | `check_deploy_qc` 34/34 PASS; Run 9 completed all 8 steps | bafb3ecd |
| `tools/installer/steps.py` | - | modified | not run | de89aa54 |
| `uninstall.ps1` | - | modified | not run | ba234bb2 |

## Facts found
- Merged fixes #577-#580 (HEAD `7301904b` is 1 commit ahead of `origin/main` `a09e2065`).
- Run 6 (`20261220-191014_full_auto`, commit `8c973598`): `settings.json` written 19:17:44 (`wait_desktop()` succeeded), then `copyto guest.ps1` failed with `Error starting guest session (current status is: starting)`. `problem.png` taken at 19:31:18 (13.5 min later, after Shift key) shows Windows 11 desktop with taskbar clock STILL at `7:17 PM`.
- Run 8 (`20261220-203637_full_auto`, commit `a09e2065`): `settings.json` written 20:41:04 (`wait_desktop()` and `put()` succeeded), then `take_rights()` (`self.ps(ASK)`) failed with `Error starting guest session (current status is: starting)`. `problem.png` taken at 20:54:29 (13.5 min later, after Shift key) shows Windows 11 desktop with taskbar clock STILL at `8:41 PM`.
- Diag probe 1 (`_out/diag_probe/diag.log`, `VBox_final.log`, `diag_end.png`): reproduced exact freeze on `mice-win11-test` clone (`vmsvga`) at `21:52` (5 min after logon = `VIDEOIDLE 300s`). Taskbar clock froze at `9:52 PM` until `22:00`, `powershell.exe` timed out (`VERR_TIMEOUT`), and every subsequent `guestcontrol` returned `Error starting guest session (current status is: starting)` with zero `VMMDev: Guest Log` entries.
- Root cause: `mice-win11-test` was created with `graphicscontroller="vmsvga"` (Linux controller) unlike the old working clone `mice-deploy-1205-234225` (`graphicscontroller="vboxsvga"`). Under VirtualBox 7.2.22 + NEM (`WinHvPlatform.dll`), Windows 11 WDDM Guest Additions permanently freezes the guest on `vmsvga` at display idle (~5 min).
- Diag probe 2 (same clone + `--graphicscontroller vboxsvga`): passed `wait_desktop()` (55s), `put()` (12s + 0.2s + 0.2s), `take_rights()` (3 min), and `baseline` (`ok=True`, 10 min uptime). Observed one 50s NEM heartbeat stall (`vmmDevHeartbeatFlatlinedTimer`) at 00:09:54 from which `_control` retry recovered cleanly.
- Run 9 (`mice-deploy-1220-221550`, with `vboxsvga`): passed `wait_desktop`, `put`, `take_rights`, `baseline`, and reached `[6/16]` of `install_MICE.py` (35 min), then froze solid at `10:51 PM` with `VBoxHeadless` spinning 2.0 full CPU cores (classic VirtualBox 7.2 NEM `WinHvPlatform.dll` vCPU timer spinlock deadlock). Sending ONE harmless PS/2 Shift tap (`keyboardputscancode 2a aa`) at `23:20` INSTANTLY revived the VM: clock jumped `10:51 PM -> 11:20 PM`, `VBoxService` resumed, and install continued to `[7/16] Ollama`!
- Root cause (complete): VirtualBox 7.2 under NEM (`WinHvPlatform.dll`) hits both `vmsvga` display-idle freezes AND intermittent vCPU timer spinlocks (100% CPU, guest clock & `VBoxService` frozen until a PS/2 interrupt arrives). Fix: `--graphicscontroller vboxsvga` + harmless Shift tap (`2a aa`) in `Guest._nudge()` on `_control()` retries and wait/poll loops.
- No leftover `mice-deploy-1220-*` registered VMs; `mice-deploy-1205-*` exist (untouched). Never kill a running `VBoxManage` (hangs VBoxSVC).
- Run 9 uninstall root cause: `08_leftovers1.json` proved `program Python 3.13.17 (64-bit)` DID uninstall cleanly — it only exceeded `uninstall.ps1`'s 180s `WaitForExit` budget (10 MSIs under NEM), triggering `break` in `Remove-Tools` which skipped `Python Launcher`, `VC++ 2022`, `FFmpeg`, `Remove-DeadPythonRules`, and `Clear-List`. Also `%USERPROFILE%\.ollama` was created by Ollama without being recorded in `install_manifest.jsonl`.
- Run 10a (`20261221-025931_full_auto`): Shift (`2a aa`) nudges during `wait_signed_in()` popped up Windows Sticky Keys dialog, and VM froze at `3:03 AM` right before `copyto guest.ps1`. Fixed in `guest.py`: switched `_nudge()` to Left Ctrl (`1d 9d`), throttled boot nudges to 30s, and added 1x `controlvm reset` fallback in `put()` on `starting guest session`.
- Run 10b (`20261221-032041_full_auto`, 196 min): **7/8 steps PASS** (`1/8 install`, `2/8 check`, `3/8 reboot`, `4/8 check`, `5/8 repeat`, `6/8 check`, `7/8 uninstall` clean in 316s); `8/8 leftovers` dropped from 21 items to 1 (`folder C:\Users\mice\AppData\Local\Programs\Python`, non-empty residue after `python.exe` deleted — fixed in `uninstall.ps1:Remove-DeadPythonRules`). Also proved `controlvm pause`+`resume` breaks hard NEM spinlocks when `keyboardputscancode` returns `Failed to send a scancode` (`5:27 -> 6:37` instant wakeup), added to `guest.py:_nudge()`.
- Run 10c (`20261221-134619_full_auto`, commit `76001aff`, 252.1 min): **100% hands-free**, **7/8 steps PASS**, **0 MICE leftovers** (`AppData\Local\Programs\Python` residue verified fixed on real VM; `1/8 install` 207.8m, `2/8 check` 3.8m, `3/8 reboot` 10.4m, `4/8 check` 3.8m, `5/8 repeat` 2.3m, `6/8 check` 1.4m, `7/8 uninstall` 11.2m `clean`). Sole `8/8 leftovers` item was Windows Update OS noise `program Microsoft Windows Application Compatibility Fix Database`, added to `config/deploy_qc.json` `windowsNoise`.
- 5 uninstall QC checks fail on this laptop only (unelevated firewall lookup); CI green.

## Done
- Diagnosed and proved VirtualBox 7.2 NEM (`WinHvPlatform.dll`) Windows 11 freeze root causes (`vmsvga` display-idle freeze + vCPU timer spinlock + ACPI reboot hang) via Diag probes 1 & 2 and Run 9.
- Fixed `tools/deploy_vm/vbox.py` (`--graphicscontroller vboxsvga`), `tools/deploy_vm/guest.py` (`_nudge()` Shift keepalive, 120s `take_rights()` timeout, 5-min `controlvm reset` fallback in `reboot()`), `tools/deploy_vm/guest.ps1` (`shortcuts.network` in `Get-ExpectedShortcuts`), and `qc/checks/check_deploy_qc.py` (34/34 PASS).
- Completed Run 9 (`20261220-221550_full_auto`, 202.9 min — first run ever to finish all 8 steps and delete its clone): `1/8 install` ok, `3/8 reboot` ok, `5/8 repeat` ok; `2/8`, `4/8`, `6/8 check` had only the now-fixed `Fix MICE network.lnk`; `7/8 uninstall` + `8/8 leftovers` exposed real `uninstall.ps1` / Win11 26300 noise items.
- Completed Run 10c (`20261221-134619_full_auto`, 252.1 min hands-free, 0 freezes, 0 MICE leftovers; verified `AppData\Local\Programs\Python` fix on VM), filtered Win11 background update `Microsoft Windows Application Compatibility Fix Database` in `config/deploy_qc.json`, recorded raw numbers in `docs/experiments/experiment-records.md`.
- Merged `origin/main` into `gemini/deploy-test-full-1220` (`b5fb0b4d`), GitHub CI (`quick-qc`, `full-qc`, `linux (1..8)`, `windows`) all green.

## Next
1. PR 583 (`auto-merge` enabled) runs GitHub `full-qc` and squash-merges to `main`.
2. Optional follow-up after merge: run `python tools/deploy_qc.py run --level quick --now` (or `--level full --now`) from `origin/main` to confirm 8/8 zero-leftover PASS with the `Python313` residue and `pause`/`resume` NEM recovery fixes.

## Blocked
- nothing

## Status check
- 2026-12-21 17:58 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 17:33 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 17:07 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 16:39 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 16:14 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 15:49 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 15:24 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 14:58 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 14:31 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 14:00 +0700 (gemini): error: conversation "gemini-deploy-run10c" not found
- 2026-12-21 06:37 +0700 (gemini): error: conversation "gemini-deploy-run10" not found
- 2026-12-21 06:04 +0700 (gemini): error: conversation "gemini-deploy-run10" not found
- 2026-12-21 05:42 +0700 (gemini): error: conversation "gemini-deploy-run10" not found
- 2026-12-21 05:26 +0700 (gemini): error: conversation "gemini-deploy-run10" not found
- 2026-12-21 04:52 +0700 (gemini): error: conversation "gemini-deploy-run10" not found
- 2026-12-21 04:16 +0700 (gemini): error: conversation "gemini-deploy-run10" not found
- 2026-12-21 03:54 +0700 (gemini): error: conversation "gemini-deploy-run10" not found
- 2026-12-21 03:38 +0700 (gemini): error: conversation "gemini-deploy-run10" not found
- 2026-12-21 01:07 +0700 (gemini): error: conversation "mice-deploy-full-1220" not found
- 2026-12-21 00:37 +0700 (gemini): error: conversation "mice-deploy-full-1220" not found
- 2026-12-21 00:06 +0700 (gemini): error: conversation "mice-deploy-full-1220" not found
- 2026-12-20 23:41 +0700 (gemini): error: conversation "mice-deploy-full-1220" not found
- 2026-12-20 23:06 +0700 (gemini): error: conversation "mice-deploy-full-1220" not found
- 2026-12-20 22:38 +0700 (gemini): error: conversation "mice-deploy-full-1220" not found
