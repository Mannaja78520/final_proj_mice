# Close the task files whose work is merged

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: simple
Queue: auto
Kind: project
Conversation: auto-202612231614
Lease-until: 2026-12-23 23:59 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 23:14 +0700
Branch: claude/close-merged-tasks-1223
Last commit: -
Plan: -

## Goal
The board lists 6 tasks whose pull request is merged but whose task file is still open, so an AI may start them again. Close them.

## Requirements and decisions
- 2026-12-23 (project thread, user): spread the waiting computer work over the available AIs and really do it.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi.
- Accepted when: `python tools/handoff.py board --all` shows none of them under MERGED, unfinished points are carried over in the archive line, QC green and PR merged.

## Doing now
1. `python tools/handoff.py board --all` lists them. For each one read its file and compare every open point with the merged PR.
2. Close only those that are really finished with `python tools/handoff.py tidy --close <name> --left "<what is still open and where it continues>"`. A task with real work left stays open; say which one in this file.
3. Leave `plan-first-1223`, `lang-rescan-1223`, `vram-plan-1126` and every paused task alone.
4. `--changed` QC, PR with `auto-merge`. Only files under `handoff/` change, so no change-log entry.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ec6948ad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/archive/tasks_done.md` | Archived 3 closed tasks (`close-done-tasks-1223`, `merged-lease-1223`, `web-visual-1223`) | modified | pending `--changed` | uncommitted |
| `handoff/tasks/close-done-tasks-1223.md` | Closed merged task | deleted | pending `--changed` | uncommitted |
| `handoff/tasks/merged-lease-1223.md` | Closed merged task | deleted | pending `--changed` | uncommitted |
| `handoff/tasks/web-visual-1223.md` | Closed merged task; carried translation notes to `lang-rescan-1223` | deleted | pending `--changed` | uncommitted |
| `handoff/tasks/close-merged-tasks-1223.md` | Recorded closed and kept-open tasks | modified | n/a | this checkpoint |

## Facts found
- Board listed 7 tasks under `MERGED`:
  - Closed (3): `close-done-tasks-1223`, `merged-lease-1223`, `web-visual-1223` (carried translation notes to `lang-rescan-1223`).
  - Kept open (4):
    - `handoff-old-tasks-1223`: `handoff.py tidy --close` refused (`has a worker that still runs`).
    - `lab-test-1219`: real hardware lab work still open (waiting for nong on WiFi/RS485).
    - `real-robot-all-1223`: real hardware work still open (English show crash backtrace via ESP32 USB, TV by-eye, ESP-NOW, BRIO, gachapon, speaker by ear).
    - `watcher-main-code-1223`: file exists only on checkout `watcher-main-code-1223`, not on `main` or this worktree.

## Done
- Audited all 7 `MERGED` tasks from `python tools/handoff.py board --all`.
- Closed 3 finished tasks with `python tools/handoff.py tidy --close` and updated `docs/archive/tasks_done.md`.

## Next
1. Run `python qc/run_qc.py --changed --quiet`.
2. Commit, push `claude/close-merged-tasks-1223`, open PR with `auto-merge`.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
