# Start AI Watch from the main folder's code, never from a task worktree

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: normal
Queue: auto
Kind: project
Conversation: auto-202612231600
Lease-until: 2026-12-23 23:45 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 23:05 +0700
Branch: claude/watcher-main-code-1223
Last commit: 890cdc42
Plan: -

## Goal
AI Watch must always run the code of the main folder. On 2026-12-23 a `queue`, `send` or `claim` typed in a task worktree started the one shared watcher from that worktree's old code, which then handed a user's task to the wrong AI twice.

## Requirements and decisions
- 2026-12-23 (project thread, user): spread the waiting computer work over the available AIs and really do it.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi.
- Evidence: `ensure_running` and `launch_spec` in `tools/ai_watch.py` use `Path(__file__)`, so the worktree that calls them decides the code.
- Accepted when: a start asked for from a worktree launches the main worktree's `tools/ai_watch.py` with the main worktree's config; a checkout without a main worktree still starts its own copy; a test fails on the old code; QC green and PR merged.

## Doing now
1. Commit changes, push branch, open PR with `auto-merge`.
2. Follow PR through CI and merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 890cdc42

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/ai_watch.py` | Add `main_file()` via `main_worktree()`; prefer main worktree script/config in `load_cfg`, `make`, `cmd_start`, `ensure_running`, `launch_spec` | modified | `check_ai_watch` + `check_ai_failover` PASS (179/0) | uncommitted |
| `qc/checks/check_ai_watch.py` | Add `_main_code_start` covering worktree start, main start, standalone repo, and plain fallback with fake Popen | modified | `check_ai_watch` PASS (65/0) | uncommitted |
| `docs/changelog/entries/2026-12-23-watcher-main-code-1223.md` | Changelog entry for watcher main-worktree start fix | added | pending `--changed` | uncommitted |
| `docs/CHANGELOG.md` | Rebuilt changelog via `tools/changelog.py build` | modified | pending `--changed` | uncommitted |
| `handoff/tasks/watcher-main-code-1223.md` | Record progress, facts, and file status | modified | n/a | this checkpoint |

## Facts found
- `roots()` in `tools/ai_watch.py` reads `RepoLayout` rename config for the desktop shortcut launcher, not `main_worktree()`; reusing `main_worktree()` via a small `main_file()` helper fits both real worktrees and isolated temp tests.
- `load_cfg(None)`, `make()`, `ensure_running()`, `cmd_start()`, and `launch_spec()` previously read `LAYOUT.work`, `root_p`, or `Path(__file__)`, allowing a linked worktree to launch its own code and config.

## Done
- Implemented `main_file()` and updated `tools/ai_watch.py`.
- Added `_main_code_start()` in `qc/checks/check_ai_watch.py`.
- Added changelog entry and rebuilt `docs/CHANGELOG.md`.
- Ran `python qc/run_qc.py --no-build check_ai_watch check_ai_failover` -> PASS (179 passed, 0 failed).

## Next
1. Rebuild changelog, run `python qc/run_qc.py --changed --quiet`.
2. Commit, push `claude/watcher-main-code-1223`, open PR with `auto-merge`, wait for merge.

## Blocked
- nothing
