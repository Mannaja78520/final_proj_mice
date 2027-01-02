# Close the board tasks whose work is already merged

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: gemini
Queue-reason: explicit queue
Priority: urgent
Tier: simple
Queue: auto
Kind: project
Conversation: auto-20270102130823
Lease-until: 2027-01-02 13:53 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 13:08 +0700
Branch: claude/close-merged-tasks-0102
Last commit: -
Plan: -

## Goal
User 2027-01-02 (thread): share out the work that is left. The board shows about 55 tasks whose PR is merged and whose file is still open, so nobody can see what is really left. Done when `python tools/handoff.py tidy` lists only tasks with real work left.

## Requirements and decisions
- For each task of `python tools/handoff.py tidy`: read its Goal, Next and Blocked, and prove on GitHub and in the code of main that the Next steps were done.
- Done: `python tools/handoff.py tidy --close <name>`. Done except a step that needs the robot, a board, a camera, a person or an account: close it with `--left` and put that step in `handoff/tasks/lab-day.md` (robot, boards, cameras) or `handoff/tasks/leftover-verify-1223.md` (the rest), if it is not there yet.
- Real software work left: leave it open and write one clear Next step. Not sure: leave it open.
- Never touch a task with a live lease, and never delete experiment numbers.

## Objections
<before any code: what is wrong, unclear or missing in the ask, and what you checked, with a `file`, `command` or PR #>

## Doing now
Not started. Files: handoff/tasks/*.md only.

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
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. `python tools/handoff.py tidy`, ten tasks at a time, one PR.

## Blocked
- nothing

