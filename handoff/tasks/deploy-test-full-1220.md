# Finish VM full deploy test (run 9+)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:deploy-test
Conversation: mice-deploy-full-1220
Lease-until: 2026-12-20 22:29 +0700
Status: doing
Waiting-for:
Updated: 2026-12-20 21:44 +0700
Branch: gemini/deploy-test-full-1220
Last commit: 7301904b
Plan: -

## Goal
Make `python tools/deploy_qc.py run --level full --now` pass on VM `mice-win11-test` by finding and fixing the root cause of `Error starting guest session (current status is: starting)` seen in runs 6 and 8, then verifying with a real full run, recording results in `docs/experiments/experiment-records.md`, adding a changelog entry, running `python qc/run_qc.py --changed --quiet`, and opening a PR labeled `auto-merge`.

## Requirements and decisions
- 2026-12-20 user (Thai): continue VM deploy test via Gemini or Codex because Claude is near its limit. Bypass dispatch allowed by user.
- 2026-12-20 user: work only in this worktree and own temp folders; never kill a running `VBoxManage`; run VM test in background with a done file (no polling loops, no popup windows); do not write the thesis.

## Doing now
Diagnosing root cause of `Error starting guest session (current status is: starting)` by running a bounded diagnostic probe on a throwaway clone of `mice-win11-test` to capture per-call `guestcontrol` timings, `VMState`, `guestproperty`, and `VBox.log` at the exact failure boundary.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7301904bbbdac21e3ddc69a02d5f8c4a90a114e8

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/deploy-test-full-1220.md` | updated facts, doing now, file status | modified | n/a | this checkpoint |

## Facts found
- Merged fixes #577-#580 (HEAD `7301904b` is 1 commit ahead of `origin/main` `a09e2065`).
- Run 6 (`20261220-191014_full_auto`, commit `8c973598`): `settings.json` written 19:17:44 (`wait_desktop()` succeeded), then `copyto guest.ps1` failed with `Error starting guest session (current status is: starting)`. `problem.png` taken at 19:31:18 (13.5 min later, after Shift key) shows Windows 11 desktop with taskbar clock STILL at `7:17 PM`.
- Run 8 (`20261220-203637_full_auto`, commit `a09e2065`): `settings.json` written 20:41:04 (`wait_desktop()` and `put()` succeeded), then `take_rights()` (`self.ps(ASK)`) failed with `Error starting guest session (current status is: starting)`. `problem.png` taken at 20:54:29 (13.5 min later, after Shift key) shows Windows 11 desktop with taskbar clock STILL at `8:41 PM`.
- Run 4 (`20261220-182351_full_auto`): `copyto guest.ps1` failed 48s after `settings.json` with `VBOX_E_IPRT_ERROR ... WaitForArray(..., 30 * 1000, ...)`.
- VirtualBox 7.2.22r175245 on this laptop runs in NEM mode (`WinHvPlatform.dll`, VT-x unavailable); base VM `mice-win11-test` snapshot `clean-win11` has Win11 Pro 10.0.26300.9457, GA 7.2.22, 4 vCPUs, EFI, vmsvga; baseline power settings: `VIDEOIDLE 300` (5 min), `STANDBYIDLE 900` (15 min).
- Both Run 6 and Run 8 taskbar clocks froze at the exact minute `settings.json` was written — strong clue that either the guest OS freezes under NEM or `VBoxService`/display stops responding right after the first `guestcontrol` calls.
- No leftover `mice-deploy-1220-*` registered VMs; `mice-deploy-1205-*` exist (untouched). Never kill a running `VBoxManage` (hangs VBoxSVC).
- 5 uninstall QC checks fail on this laptop only (unelevated firewall lookup); CI green.

## Done
- Inspected run 6/8 logs, `result.json`, `settings.json`, `problem.png`, `tools/deploy_vm/{vbox,guest,session}.py`, `guest.ps1`, `config/deploy_qc.json`, and `mice-win11-test` VM config/logs.

## Next
1. Run bounded diagnostic probe on a throwaway clone to capture `VBox.log`, `VMState`, `guestproperty`, and per-call `guestcontrol` behavior through `wait_desktop` -> `put` -> `take_rights` -> `baseline`.
2. Fix the verified root cause in `tools/deploy_vm/*` (+ regression check in `qc/checks/check_deploy_qc.py`).
3. Run `python tools/deploy_qc.py run --level full --now` in background with a done file, wait for completion, verify PASS.
4. Record results in `docs/experiments/experiment-records.md`, add changelog entry, run `python qc/run_qc.py --changed --quiet`, open PR labeled `auto-merge`.

## Blocked
- nothing
