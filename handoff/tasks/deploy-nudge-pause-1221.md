# Deploy test: wake a frozen VM with pause/resume (run 11)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Kind: project
Tier: architect
Queue-reason: wake
Queue: auto
Conversation: auto-202612211901
Lease-until: 2026-12-22 04:08 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 03:08 +0700
Branch: gemini/deploy-nudge-pause-1221-resume-1222
Last commit: dc31db99
Plan: -

## Goal
Finish the VM full deploy test: run 11 froze again before install; wake it with pause/resume and confirm 8/8.

## Requirements and decisions
- 2026-12-20/21 user (project chat): finish the VM test; Gemini or Codex may do it because Claude is near its limit.

## Doing now
Tracking active Run 13 VM (`mice-deploy-1222-012426`, detached driver PID 45752, `1/8 install` `friend_apps`) to 8/8 PASS completion after verifying `guest.py` + `check_deploy_qc.py` with 3/3 `sabotage.py` catches and changelog entry.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 166b60cc

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | regenerated changelog page | modified | `changelog.py check` ok (`qc/last_run.log`) | b162f948 |
| `docs/changelog/entries/2026-12-22-deploy-preinstall-freeze-reset.md` | changelog entry for pre-install freeze logging and reset recovery | added | `changelog.py check` ok (`qc/last_run.log`) | b162f948 |
| `qc/checks/check_deploy_qc.py` | verify `_unfreeze()` logging and `take_rights()` 1x pre-install reset + `C:\qc` restore | modified | `check_deploy_qc` 37/37 + `sabotage.py` 3/3 (`qc/last_run.log`) | b162f948 |
| `tools/deploy_vm/guest.py` | unify `SESSION_STUCK`, log `_unfreeze()`, surface `last_err`, 1x `controlvm reset` + `_copy_qc_files()` restore in `take_rights()` | modified | `check_deploy_qc` 37/37 + `sabotage.py` 3/3 (`qc/last_run.log`) | b162f948 |

## Facts found
- Run 11 froze about 4 min after start, run 12 about 6 min; both before `00_ready.done`. Guest taskbar clock stops.
- Run 12 `problem.png` showed an empty elevated PowerShell window (UAC accepted) with taskbar clock frozen at 8:17 PM while run stopped at 8:25 PM; `take_rights()` masked the real `00_ready.done` error by printing `ASK`'s `'asked'` and `_unfreeze()` logged nothing.
- Quick probe `mice-deploy-1222-003922` (`--level quick --steps leftovers --keep`, `vboxsvga`, `166b60cc`) passed in 11 min with 0 freezes; `VBox.log` showed clean boot and UAC acceptance (`00_baseline.json`: `VIDEOIDLE 300`, `STANDBYIDLE 900`, `HIBERNATEIDLE 10800`); clone deleted.
- Unified `SESSION_STUCK` across `_control()`, `put()`, and `take_rights()`, added `_unfreeze()` logging, `last_err` surfacing, and 1x `controlvm reset` + `wait_desktop()` + `_copy_qc_files()` recovery in `take_rights()` so a hard pre-install reset also restores `C:\qc\{guest.ps1,settings.json}`.
- Detached Run 13 driver (`PID 45752`, `mice-deploy-1222-012426`, `VBox.log` 0 freezes) completed Python env, 2.5 GB Ollama pull (`02:12:56`), and speech models (`02:16:43`), now installing `friend_apps`.

## Done
- PR 590 merged; runs 11 and 12 recorded.
- Quick probe passed and `VBox.log` inspected; `guest.py` + `check_deploy_qc.py` updated, verified (`37 passed, 0 failed`), proven with 3/3 `tools/sabotage.py` catches, and changelog built.

## Next
1. Finish Run 13 (`python tools/deploy_qc.py run --level full --profile auto --ref main`) and confirm 8/8 PASS.
2. Record Run 13 in `docs/experiments/experiment-records.md`, add changelog, run `--changed` QC, push, open PR with `auto-merge`, and follow to merge.

## Blocked
- nothing
