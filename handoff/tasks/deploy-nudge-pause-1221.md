# Deploy test: wake a frozen VM with pause/resume (run 11)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation: deploy-run11
Lease-until: 2026-12-21 20:45 +0700
Status: doing
Waiting-for:
Updated: 2026-12-21 20:00 +0700
Branch: claude/deploy-nudge-pause-1221
Last commit: -
Plan: -

## Goal
Finish the VM full deploy test: run 11 froze again before install; wake it with pause/resume and confirm 8/8.

## Requirements and decisions
- 2026-12-20/21 user (project chat): finish the VM test; Gemini or Codex may do it because Claude is near its limit.

## Doing now
QC done; pushing, opening PR, then starting run 12 from this worktree (detached, log `_out/run12.log`, done file `_out/run12.done`).

## File status
Baseline: 2283f835

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/deploy_vm/guest.py` | pause/resume on every third failed session | modified | `check_deploy_qc` 36/36 | this checkpoint |
| `qc/checks/check_deploy_qc.py` | test a frozen guest that takes keys | modified | 36/36 | this checkpoint |
| `docs/changelog/entries/2026-12-21-deploy-unfreeze-vm.md` | entry | added | `--changed` | this checkpoint |
| `docs/CHANGELOG.md` | rebuilt | modified | `--changed` | this checkpoint |
| `docs/experiments/experiment-records.md` | run 11 record | modified | not run | this checkpoint |

## Facts found
- Run 11: guest clock stuck at 19:42, host gave up 19:56. Cause of the fix not yet proven on a real run.
- 5 `check_uninstall` failures are laptop-only (firewall rule needs admin).

## Done
- Run 11 recorded.

## Next
1. Read `_out/run12.done` / `_out/run12.log`; if 8/8 pass, record it, `handoff.py done` both deploy tasks.

## Blocked
- nothing
