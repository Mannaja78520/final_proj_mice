# Deploy test: wake a frozen VM with pause/resume (run 11)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Kind: project
Tier: architect
Queue-reason: escalate
Queue: auto
Conversation: auto-202612211851
Lease-until: 2026-12-22 02:36 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 01:51 +0700
Branch: gemini/deploy-nudge-pause-1221-resume-1222
Last commit: b2dfbd58
Plan: -

## Goal
Finish the VM full deploy test: run 11 froze again before install; wake it with pause/resume and confirm 8/8.

## Requirements and decisions
- 2026-12-20/21 user (project chat): finish the VM test; Gemini or Codex may do it because Claude is near its limit.

## Doing now
Running full 8/8 VM deploy test (`Run 13`, `--level full --profile auto --ref main`) after quick probe passed (11 min, 0 freezes) and `tools/deploy_vm/guest.py` pre-install reset + unfreeze logging fix passed `check_deploy_qc` (37/37).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 166b60cc

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `qc/checks/check_deploy_qc.py` | verify `_unfreeze()` logging and `take_rights()` 1x pre-install reset recovery | modified | `check_deploy_qc` 37/37 pass | 458de327 |
| `tools/deploy_vm/guest.py` | log `_unfreeze()`, surface `last_err` in `take_rights()`, 1x `controlvm reset` fallback before install if freeze survives pause/resume | modified | `check_deploy_qc` 37/37 pass | 458de327 |

## Facts found
- Run 11 froze about 4 min after start, run 12 about 6 min; both before `00_ready.done`. Guest taskbar clock stops.
- Run 12 `problem.png` showed an empty elevated PowerShell window (UAC accepted) with taskbar clock frozen at 8:17 PM while run stopped at 8:25 PM; `take_rights()` masked the real `00_ready.done` error by printing `ASK`'s `'asked'` and `_unfreeze()` logged nothing.
- Quick probe `mice-deploy-1222-003922` (`--level quick --steps leftovers --keep`, `vboxsvga`, `166b60cc`) passed in 11 min with 0 freezes; `VBox.log` showed clean boot and UAC acceptance (`00_baseline.json`: `VIDEOIDLE 300`, `STANDBYIDLE 900`, `HIBERNATEIDLE 10800`); clone deleted.
- Added `_unfreeze()` logging, `last_err` surfacing, and 1x `controlvm reset` + `wait_desktop()` recovery in `take_rights()` (matching `put()`) so an early NEM freeze that survives pause/resume recovers instead of aborting.

## Done
- PR 590 merged; runs 11 and 12 recorded.
- Quick probe passed and `VBox.log` inspected; `guest.py` + `check_deploy_qc.py` updated and verified (`37 passed, 0 failed`).

## Next
1. Finish Run 13 (`python tools/deploy_qc.py run --level full --profile auto --ref main`) and confirm 8/8 PASS.
2. Record Run 13 in `docs/experiments/experiment-records.md`, add changelog, run `--changed` QC, push, open PR with `auto-merge`, and follow to merge.

## Blocked
- nothing
