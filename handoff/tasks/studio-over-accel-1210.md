# Port Nong Studio per-motion over-acceleration tick

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini:studio-over-accel-1210
Conversation: studio-over-accel-1210
Lease-until: 2026-12-11 04:07 +0700
Status: doing
Updated: 2026-12-11 03:22 +0700
Branch: claude/studio-over-accel-1210
Last commit: -
Plan: -

## Goal
Port ONLY the Nong Studio per-motion over-acceleration tick from local branch `task/rl-video-1203` (commits `1a173599`, `80ec1f17`, records in `3ed4eab3`) onto `claude/studio-over-accel-1210` from `origin/main` (`4548dc25`). Rule: a ticked motion on a real module asks confirmation only when speed is above the servo spec. Rebuild built files (`tools/build_web.py`, `tools/systems.py build`, `tools/changelog.py build`), prove `check_over_accel` with `tools/sabotage.py`, run scoped QC, push, open PR with `auto-merge`.

## Doing now
Claiming task lease and inspecting `1a173599`, `80ec1f17`, `3ed4eab3` on `task/rl-video-1203`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4548dc25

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
