# Keep Claude for decision and review work only

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Updated: 2026-12-11 18:28 +0700
Branch: claude/claude-reserve-1211
Last commit: -
Plan: -

## Goal
<the user's ask, in their words if possible>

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

## User order (2026-12-11 18:27)
Save Claude quota: other AIs take the work, even if it waits for their reset. Policy: config/ai_agents.json (_order_why).
Done: reserve + order, checks, sabotage 1/1. Next: PR, then restart AI Watch from origin/main.
