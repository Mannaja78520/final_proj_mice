# Deploy test: wake a frozen VM with pause/resume (run 11)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Kind: project
Tier: architect
Queue-reason: ai_watch gave up after 5 round(s), 4 without progress
Queue: auto
Conversation: auto-202612220330
Lease-until: 2026-12-22 11:15 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 10:30 +0700
Branch: gemini/deploy-nudge-pause-1221-resume-1222
Last commit: 2c11a5c5
Plan: -

## Goal
Finish the VM full deploy test: run 11 froze again before install; wake it with pause/resume and confirm 8/8.

## Requirements and decisions
- 2026-12-20/21 user (project chat): finish the VM test; Gemini or Codex may do it because Claude is near its limit.
- 2026-12-22 acceptance: full deploy 8/8 with zero leftovers, freeze recovery regression proof, changed QC and independent review, PR merged. Retain optional installer warnings and distinguish the installed ref from subsequent host-harness fixes.

## Doing now
Run 13 finished 8/8 PASS. PR #597 draft and GitHub quick/full QC green on `0cb81e76`. Local gate recovery now uses the same clean Windows QC clone with full Git binaries and adequate guest CPU/RAM; rerun serial changed QC with unchanged checks and guards.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 78da3f6c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | regenerated changelog page | modified | `changelog.py check` ok (`qc/last_run.log`) | b162f948 |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-22-deploy-preinstall-freeze-reset.md` | changelog entry for pre-install freeze logging and reset recovery | added | `changelog.py check` ok (`qc/last_run.log`) | b162f948 |
| `docs/experiments/experiment-records.md` | append Run 13 setup, timings, warnings, and verdict | modified | raw `result.json` 8/8, zero leftovers | 3421cfca |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `qc/checks/check_deploy_qc.py` | verify `_unfreeze()` logging and `take_rights()` 1x pre-install reset + `C:\qc` restore | modified | `check_deploy_qc` 37/37 + `sabotage.py` 3/3 (`qc/last_run.log`) | b162f948 |
| `tools/deploy_vm/guest.py` | unify `SESSION_STUCK`, log `_unfreeze()`, surface `last_err`, 1x `controlvm reset` + `_copy_qc_files()` restore in `take_rights()` | modified | `check_deploy_qc` 37/37 + `sabotage.py` 3/3 (`qc/last_run.log`) | b162f948 |

## Facts found
- Run 11 froze about 4 min after start, run 12 about 6 min; both before `00_ready.done`. Guest taskbar clock stops.
- Run 12 `problem.png` showed an empty elevated PowerShell window (UAC accepted) with taskbar clock frozen at 8:17 PM while run stopped at 8:25 PM; `take_rights()` masked the real `00_ready.done` error by printing `ASK`'s `'asked'` and `_unfreeze()` logged nothing.
- Quick probe `mice-deploy-1222-003922` (`--level quick --steps leftovers --keep`, `vboxsvga`, `166b60cc`) passed in 11 min with 0 freezes; `VBox.log` showed clean boot and UAC acceptance (`00_baseline.json`: `VIDEOIDLE 300`, `STANDBYIDLE 900`, `HIBERNATEIDLE 10800`); clone deleted.
- Unified `SESSION_STUCK` across `_control()`, `put()`, and `take_rights()`, added `_unfreeze()` logging, `last_err` surfacing, and 1x `controlvm reset` + `wait_desktop()` + `_copy_qc_files()` recovery in `take_rights()` so a hard pre-install reset also restores `C:\qc\{guest.ps1,settings.json}`.
- Run 13 (`PID 45752`, `mice-deploy-1222-012426`) ended at 03:44 with 8/8 PASS, 139.6 min, 12.4 GB used, 23 removed items, no leftovers. Raw evidence `_out/deploy_qc/20261222-012426_full_auto/result.json`; detached process exited, no running VMs. Installed ref `main` at `166b60cc`; the host driver started after `458de327` but before `b162f948`, so post-reset file restoration is regression-tested rather than exercised by this real run. Optional FFmpeg/Photobooth/All-Jao/Reconize warnings remain.

## Done
- PR 590 merged; runs 11 and 12 recorded.
- Quick probe passed and `VBox.log` inspected; `guest.py` + `check_deploy_qc.py` updated, verified (`37 passed, 0 failed`), proven with 3/3 `tools/sabotage.py` catches, and changelog built.
- Run 13 completed successfully, raw phase evidence inspected, and experiment record appended.
- Merged `origin/main` at `78da3f6c` into task branch (`01107070`); regenerated conflicting changelog, check passed. Codex hard advisor reviewed `3421cfca` and approved the unchanged runtime/test diff (verified identical to `01107070`). It noted the independent `put()` reset allowance and persistent-failure/one-reset assertion coverage gap; no severe findings.
- Host `--changed --quiet` at 04:44 returned 436 pass/6 fail. Deploy regression 37/37. Failures: `check_drive_root_guard` sandbox is nested in managed TEMP; five `check_uninstall` assertions encounter the live PC's `MICE-LAN` rule. Neither check nor the relevant uninstall/guard code changed in this PR. Raw `qc/last_run.log` and `_out/deploy_qc/run13-changed-qc.done.json`. Do not remove/modify the live firewall. Isolated Windows gate is the recovery path.
- Isolated gate attempts preserved under `_out/deploy_qc/run13-isolated-gate/`: first clone setup failed on PowerShell nested quotes, fixed launcher; second clone verified exact source and passed drive-root guard (11/11). Parallel QC stalled under 6 GB guest reserve; stopped only own QC tree and reran serial. Serial result `gate-serial-qc.log` shows three environment crashes (PowerShell 15s timeouts in deploy and uninstall, local Git clone access violation with incomplete portable runtime), 25% CPU cap on 4-vCPU guest, 574s wall. Change clone to 8 vCPUs/8 GB within host capacity and use complete Git executable layout, then rerun existing serial gate. No source or tests changed.
- Draft PR #597: GitHub `quick-qc` and `full-qc` passed `0cb81e76`, including Windows job. Local isolation still pending.

## Next
1. Finish isolated changed QC after correcting VM capacity and Git runtime layout; retain evidence, delete only the owned clone.
2. Mark PR #597 ready and add `auto-merge` after the gate passes; track quick/full QC at latest head, merge, archive acceptance and release lease.

## Blocked
- nothing
