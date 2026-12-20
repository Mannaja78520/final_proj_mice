# Finish VM full deploy test (run 9+)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:deploy-test
Conversation: mice-deploy-full-1220
Lease-until: 2026-12-20 23:00 +0700
Status: doing
Waiting-for:
Updated: 2026-12-20 22:15 +0700
Branch: gemini/deploy-test-full-1220
Last commit: 2a609512
Plan: -

## Goal
Make `python tools/deploy_qc.py run --level full --now` pass on VM `mice-win11-test` by finding and fixing the root cause of `Error starting guest session (current status is: starting)` seen in runs 6 and 8, then verifying with a real full run, recording results in `docs/experiments/experiment-records.md`, adding a changelog entry, running `python qc/run_qc.py --changed --quiet`, and opening a PR labeled `auto-merge`.

## Requirements and decisions
- 2026-12-20 user (Thai): continue VM deploy test via Gemini or Codex because Claude is near its limit. Bypass dispatch allowed by user.
- 2026-12-20 user: work only in this worktree and own temp folders; never kill a running `VBoxManage`; run VM test in background with a done file (no polling loops, no popup windows); do not write the thesis.

## Doing now
Running real full VM deploy test (`python tools/deploy_qc.py run --level full --now`) in background on `mice-win11-test` with `--graphicscontroller vboxsvga` fix; waiting via done file `_out/deploy_full_run9.done` (log `_out/deploy_full_run9.log`).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: a09e2065

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `qc/checks/check_deploy_qc.py` | assert clone `modifyvm` sets `--graphicscontroller vboxsvga` | modified | `check_deploy_qc` 33/33 PASS | uncommitted |
| `tools/deploy_vm/guest.py` | raise `take_rights()` `00_ready.done` poll timeout from 60s to 120s | modified | `check_deploy_qc` 33/33 PASS | uncommitted |
| `tools/deploy_vm/vbox.py` | set `--graphicscontroller vboxsvga` on throwaway clone | modified | `check_deploy_qc` 33/33 PASS; diag probe 2 passed through `baseline` | uncommitted |

## Facts found
- Merged fixes #577-#580 (HEAD `7301904b` is 1 commit ahead of `origin/main` `a09e2065`).
- Run 6 (`20261220-191014_full_auto`, commit `8c973598`): `settings.json` written 19:17:44 (`wait_desktop()` succeeded), then `copyto guest.ps1` failed with `Error starting guest session (current status is: starting)`. `problem.png` taken at 19:31:18 (13.5 min later, after Shift key) shows Windows 11 desktop with taskbar clock STILL at `7:17 PM`.
- Run 8 (`20261220-203637_full_auto`, commit `a09e2065`): `settings.json` written 20:41:04 (`wait_desktop()` and `put()` succeeded), then `take_rights()` (`self.ps(ASK)`) failed with `Error starting guest session (current status is: starting)`. `problem.png` taken at 20:54:29 (13.5 min later, after Shift key) shows Windows 11 desktop with taskbar clock STILL at `8:41 PM`.
- Diag probe 1 (`_out/diag_probe/diag.log`, `VBox_final.log`, `diag_end.png`): reproduced exact freeze on `mice-win11-test` clone (`vmsvga`) at `21:52` (5 min after logon = `VIDEOIDLE 300s`). Taskbar clock froze at `9:52 PM` until `22:00`, `powershell.exe` timed out (`VERR_TIMEOUT`), and every subsequent `guestcontrol` returned `Error starting guest session (current status is: starting)` with zero `VMMDev: Guest Log` entries.
- Root cause: `mice-win11-test` was created with `graphicscontroller="vmsvga"` (Linux controller) unlike the old working clone `mice-deploy-1205-234225` (`graphicscontroller="vboxsvga"`). Under VirtualBox 7.2.22 + NEM (`WinHvPlatform.dll`), Windows 11 WDDM Guest Additions permanently freezes the guest on `vmsvga` at display idle (~5 min).
- Diag probe 2 (same clone + `--graphicscontroller vboxsvga`): passed `wait_desktop()` (55s), `put()` (12s + 0.2s + 0.2s), `take_rights()` (3 min), and `baseline` (`ok=True`, 10 min uptime). Observed one 50s NEM heartbeat stall (`vmmDevHeartbeatFlatlinedTimer`) at 00:09:54 from which `_control` retry recovered cleanly.
- No leftover `mice-deploy-1220-*` registered VMs; `mice-deploy-1205-*` exist (untouched). Never kill a running `VBoxManage` (hangs VBoxSVC).
- 5 uninstall QC checks fail on this laptop only (unelevated firewall lookup); CI green.

## Done
- Inspected run 6/8 logs, `result.json`, `settings.json`, `problem.png`, `tools/deploy_vm/{vbox,guest,session}.py`, `guest.ps1`, `config/deploy_qc.json`, and `mice-win11-test` VM config/logs.
- Reproduced and proved root cause via diag probe 1 (`vmsvga` freeze) and diag probe 2 (`vboxsvga` pass through `baseline`).
- Patched `tools/deploy_vm/vbox.py`, `tools/deploy_vm/guest.py`, and `qc/checks/check_deploy_qc.py`.

## Next
1. Run bounded diagnostic probe on a throwaway clone to capture `VBox.log`, `VMState`, `guestproperty`, and per-call `guestcontrol` behavior through `wait_desktop` -> `put` -> `take_rights` -> `baseline`.
2. Fix the verified root cause in `tools/deploy_vm/*` (+ regression check in `qc/checks/check_deploy_qc.py`).
3. Run `python tools/deploy_qc.py run --level full --now` in background with a done file, wait for completion, verify PASS.
4. Record results in `docs/experiments/experiment-records.md`, add changelog entry, run `python qc/run_qc.py --changed --quiet`, open PR labeled `auto-merge`.

## Blocked
- nothing
