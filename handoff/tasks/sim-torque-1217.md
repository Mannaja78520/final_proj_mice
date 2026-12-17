# Nong sim: real servo stall torques, old table selectable

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-17 15:03 +0700
Branch: claude/sim-torque-1217
Last commit: -
Plan: -

## Goal
<the user's ask, in their words if possible>

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
<written and pushed BEFORE each step: what you are about to do, the files, the approach>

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
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Facts found
- User order 2026-12-17 ("แก้ sim เลย"): correct the sim torques, keep old runs reproducible.
- Only world.py reads the torques; rl_compare reuses kinematics/board_clock, not world.py.
- Checked-in nong.urdf is stale vs rig_default.json (shoulder origin 0.18 m vs 0.0915 m from the rig). Only effort= was changed here; geometry is for the user to decide.
