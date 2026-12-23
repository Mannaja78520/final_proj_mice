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
Updated: 2026-12-23 23:00 +0700
Branch: claude/watcher-main-code-1223
Last commit: -
Plan: -

## Goal
AI Watch must always run the code of the main folder. On 2026-12-23 a `queue`, `send` or `claim` typed in a task worktree started the one shared watcher from that worktree's old code, which then handed a user's task to the wrong AI twice.

## Requirements and decisions
- 2026-12-23 (project thread, user): spread the waiting computer work over the available AIs and really do it.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi.
- Evidence: `ensure_running` and `launch_spec` in `tools/ai_watch.py` use `Path(__file__)`, so the worktree that calls them decides the code.
- Accepted when: a start asked for from a worktree launches the main worktree's `tools/ai_watch.py` with the main worktree's config; a checkout without a main worktree still starts its own copy; a test fails on the old code; QC green and PR merged.

## Doing now
1. `tools/ai_watch.py` (`launch_spec`, `ensure_running`, `cmd_start`): take the script and the config from `main_worktree(...)` when that file exists there, else from this copy. Look at `roots()` first: the logon entry already chooses a place, so reuse it when it fits.
2. Add the cases to the existing check of the watcher start (find it with `python tools/systems.py which tools/ai_watch.py`): worktree start, main start, no main worktree. Use throwaway folders and a fake Popen; never start or stop the real watcher.
3. Change-log entry, `--changed` QC, PR with `auto-merge`.
Risk: the watcher is shared by all AIs. Do not restart the real one; the user's PC loads the new code by itself after the merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- none yet

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. Follow the steps under Doing now.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
