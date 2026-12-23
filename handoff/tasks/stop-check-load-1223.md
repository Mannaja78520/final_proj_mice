# AI Watch stop check must not fail only because the PC is busy

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: normal
Kind: project
Conversation: auto-202612231238
Lease-until: 2026-12-23 20:23 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 19:38 +0700
Branch: claude/stop-check-load-1223
Last commit: -
Plan: -

## Goal
`check_ai_watch` "stop turns it OFF and the process is gone within seconds" fails when the PC is busy
(seen 2026-12-23) although the watcher did stop. A slow PC must not turn a correct stop red.

## Requirements and decisions
- 2026-12-23, project thread: the user approved one small real task through AI Watch. This is that task.
- Change only the stop part of `qc/checks/check_ai_watch.py` (about lines 157-161). Do not change `tools/ai_watch.py`.
- Today the check wants `took < 15`, measured around a whole new Python process. The product itself allows
  `control.stop_wait_seconds` (20) before it kills the watcher, so 15 is stricter than the product under load.
- The check must still fail when the watcher is alive after stop, when status does not say OFF, or when the
  watcher had to be killed instead of leaving by itself (its events log has a `WATCHER STOP pid=<pid>` line only
  when it left by itself; confirm that in the code first).
- Do not only raise the number, and do not delete or skip the check.
- One changelog entry (kind fixed). No Help change: nothing a user sees changes.

## Doing now
Running final `python qc/run_qc.py --changed --quiet`, then pushing and opening PR with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: f4f6b4e8 (origin/main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `qc/checks/check_ai_watch.py` | assert `off.returncode == 0`, `AI Watch: OFF`, not alive, and `WATCHER STOP pid=<pid>` instead of `took < 15` | edited | `ai_watch` PASS 100/100 (17.5s); sabotage FAIL 99/100 (16.5s) | uncommitted |
| `docs/changelog/entries/2026-12-23-stop-check-load-1223.md` | changelog entry (kind fixed, area qc) | edited | `changelog.py build` ok | uncommitted |
| `docs/CHANGELOG.md` | generated from changelog entry | edited | `changelog.py build` ok | uncommitted |


## Facts found
- `qc/checks/check_ai_watch.py:157-161` - the stop check. `tools/ai_watch.py:286` `cmd_stop` - raises the OFF flag, waits, then kills.
- `tools/ai_watch.py:212` - `cmd_loop` writes `w.event("WATCHER STOP pid=%d" % os.getpid())` inside `finally:` only when it exits by itself; `os.kill(pid, signal.SIGTERM)` kills without running `finally:`.
- `tools/limitwatch/watcher.py:113-116` - `event()` formats lines as `YYYY-MM-DD HH:MM:SS <text>`, so checking `line.rstrip().endswith("WATCHER STOP pid=%d" % pid)` matches exact PID without prefix collisions.
- `qc/checks/check_ai_watch.py:147` - how the same check already reads `WATCHER START` lines with `status --events 50`.
- Skills used: none required (Python QC check edit only; `docs/systems/qc.md` read).

## Done
- Replaced `took < 15` check in `qc/checks/check_ai_watch.py:157-164` with `off.returncode == 0`, `"AI Watch: OFF" in st_off`, `not ai_watch.pid_alive(pid)`, and `WATCHER STOP pid=<pid>` in `status --events 50`.
- Verified pass: `python qc/run_qc.py --quiet ai_watch` -> `QC PASS  100 passed, 0 failed in 17.5s`.
- Verified sabotage fails: temporarily replaced `sh("stop")` with `sh("status")` (with cleanup `sh("stop")` after assertion) -> `QC FAIL  99 passed, 1 failed in 16.5s` on `stop turns it OFF cleanly and the process is gone`. Reverted immediately.
- Added changelog entry `docs/changelog/entries/2026-12-23-stop-check-load-1223.md` and rebuilt `docs/CHANGELOG.md`.

## Next
1. Read the lines above, change the check, run `python qc/run_qc.py --quiet ai_watch`.
2. Show that it can fail: with a temporary edit that you undo, make stop leave the process alive, and see the check go red. Write the result here.
3. Changelog entry, `python tools/changelog.py build`, `python qc/run_qc.py --changed --quiet`, push, PR with label `auto-merge`, follow it to merge.

## Blocked
- nothing
