# Auto-reload ai_watch on code changes and prevent hidden console flashes

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: 621105b9-b7ae-4322-bb99-c1d1e3925b92
Lease-until: 2026-12-14 13:29 +0700
Status: done
Waiting-for:
Updated: 2026-12-14 12:51 +0700
Branch: gemini/ai-watch-reload-1214
Last commit: 4c2e1950
Plan: -

## Goal
Prevent stale ai_watch from dispatching already-merged PRs, prevent rc_watchdog.ps1 from spawning ai_watch.py start every 3 minutes when already running or stopped, and prevent Windows 11 terminal flashes.

## Requirements and decisions
- 2026-12-14, user chat: fix all root causes so stale ai_watch doesn't re-dispatch merged PRs and hidden background tasks don't flash terminal windows.

## Doing now
Done — `python qc/run_qc.py --changed --quiet` passed 458/458; opening PR with auto-merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 8828b53c

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | changed QC | uncommitted |
| `docs/changelog/entries/2026-12-14-ai-watch-reload-1214.md` | Change log entry | added | changed QC | uncommitted |
| `qc/checks/check_ai_watch.py` | Test code_mtimes/code_changed and rc_watchdog stop/pid guards | modified | changed QC | uncommitted |
| `tools/ai_watch.py` | Auto-reload via os.execv when watcher/limitwatch code changes on disk | modified | changed QC | uncommitted |
| `tools/rc_watchdog.ps1` | Check .local/ai_watch/stop and live watcher.pid before spawning ai_watch.py start | modified | changed QC | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- 2026-12-14: Added `code_mtimes()`/`code_changed()` auto-reload in `tools/ai_watch.py` (`os.execv` when `ai_watch.py` or `limitwatch/*.py` changes on disk).
- 2026-12-14: Updated `tools/rc_watchdog.ps1` to check `.local/ai_watch/stop` and a live `watcher.pid` before spawning `python tools/ai_watch.py start`.
- 2026-12-14: Added unit tests in `qc/checks/check_ai_watch.py`; `python qc/run_qc.py --changed --quiet` passed 458 passed, 0 failed in 123.4s.

## Next
- Wait for GitHub `full-qc` + `auto-merge`.

## Blocked
- None.
