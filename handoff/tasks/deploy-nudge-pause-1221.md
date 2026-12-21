# Deploy test: wake a frozen VM with pause/resume (run 11)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Kind: project
Tier: architect
Queue-reason: wake
Queue: auto
Conversation: auto-202612212136
Lease-until: 2026-12-22 05:24 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 04:41 +0700
Branch: gemini/deploy-nudge-pause-1221-resume-1222
Last commit: 87ce5524
Plan: -

## Goal
Finish the VM full deploy test: run 11 froze again before install; wake it with pause/resume and confirm 8/8.

## Requirements and decisions
- 2026-12-20/21 user (project chat): finish the VM test; Gemini or Codex may do it because Claude is near its limit.
- 2026-12-22 acceptance: full deploy 8/8 with zero leftovers, freeze recovery regression proof, changed QC and independent review, PR merged. Retain optional installer warnings and distinguish the installed ref from subsequent host-harness fixes.

## Doing now
Run 13 finished 8/8 PASS. Recording the result, then reviewing the final host-harness diff and running changed QC before PR/merge. Remaining delivery work is scoped verification and integration (normal); original freeze investigation was hard. Avoid repeating the 139.6-minute full run solely for bookkeeping; the post-reset path requires its own regression evidence.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 166b60cc

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | regenerated changelog page | modified | `changelog.py check` ok (`qc/last_run.log`) | b162f948 |
| `docs/changelog/entries/2026-12-22-deploy-preinstall-freeze-reset.md` | changelog entry for pre-install freeze logging and reset recovery | added | `changelog.py check` ok (`qc/last_run.log`) | b162f948 |
| `docs/experiments/experiment-records.md` | append Run 13 setup, timings, warnings, and verdict | modified | raw `result.json` 8/8, zero leftovers | uncommitted |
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

## Next
1. Checkpoint evidence; independent review of the freeze recovery patch, `--changed` QC, and reconcile latest main.
2. Push, open PR with `auto-merge`, track quick/full QC and merge; archive acceptance and release lease.

## Blocked
- nothing
