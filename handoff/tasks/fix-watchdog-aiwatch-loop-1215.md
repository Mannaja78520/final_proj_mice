# Stop rc_watchdog from respawning ai_watch every 3 minutes when idle

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: 245ad1af-df00-4a22-a61d-bfadb8bb1bee
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-15 01:42 +0700
Branch: gemini/fix-watchdog-aiwatch-loop-1215
Last commit: 84eff883
Plan: -

## Goal
Stop the repeating CMD/PowerShell popup loop caused by `rc_watchdog.ps1` respawning `ai_watch.py` every 3 minutes when no AI work is leased or queued (user 2026-12-15).

## Requirements and decisions
- 2026-12-15 (user): eliminate background CMD/PowerShell popups from `ai_watch` / `rc_watchdog` permanently.

## Doing now
Running `python qc/run_qc.py --changed --quiet` on `tools/rc_watchdog.ps1` and `qc/checks/check_rc_watchdog.py`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 84eff883

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | pending | uncommitted |
| `docs/changelog/entries/2026-12-15-fix-watchdog-aiwatch-loop.md` | Changelog entry | added | pending | uncommitted |
| `qc/checks/check_rc_watchdog.py` | Regression assertion for `_out/ai_watch/watcher.pid` and `ActiveAiWork` | modified | pending | uncommitted |
| `tools/rc_watchdog.ps1` | Check `_out/ai_watch/watcher.pid` + gate on `ActiveAiWork` + `ProcessWindowStyle::Hidden` | modified | pending | uncommitted |

## Facts found
- `_out/ai_watch/events.log` + `.local/rc_watchdog.log` proved an exact 3-minute respawn loop (`01:30:57`, `01:33:57`, `01:36:56`): `rc_watchdog.ps1:278` checked `.local/ai_watch/watcher.pid` (wrong folder; `ai_watch.py` writes `_out/ai_watch/watcher.pid`) and gated on `$snap.DoingTasks -gt 0` (always true due to stale `handoff/tasks/*.md` files), so `rc_watchdog` kept launching `ai_watch.py` which then immediately auto-stopped (`WATCHER AUTO-STOP: no live lease, no queued task, no running job`).

## Done
- Fixed `tools/rc_watchdog.ps1`, added regression check in `qc/checks/check_rc_watchdog.py`, added changelog entry and rebuilt `docs/CHANGELOG.md`.

## Next
1. Push branch, open PR with `auto-merge`, release lease, and pull onto root `E:/final_proj/mice/mice_system` once merged so the live watchdog stops respawning `ai_watch` immediately.

## Blocked
- nothing
