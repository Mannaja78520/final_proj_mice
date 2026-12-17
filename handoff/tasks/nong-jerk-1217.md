# Nong: a pose that arrives mid-move keeps the arm's speed

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until: 2026-12-17 16:08 +0700
Status: doing
Waiting-for:
Updated: 2026-12-17 15:23 +0700
Branch: claude/nong-jerk-1217
Last commit: -
Plan: -

## Goal
User 2026-12-17: the robot jerks often, fix it in software. No flashing, no robot motion in this task.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
Mid-move retarget keeps speed: NongMath.h carrySpeed + NongModule::startMove, native tests, QC, PR.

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
- PASS already exists; the mc dance files have no `pass:` lines. Numbers: docs/experiments/experiment-records.md (2026-12-17 mc dance with PASS).
- Loop starvation: wait for PERF? numbers from the live dance test before changing the loop.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
