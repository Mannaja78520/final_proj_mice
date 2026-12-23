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
