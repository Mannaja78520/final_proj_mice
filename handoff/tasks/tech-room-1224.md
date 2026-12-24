# Technician page

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: 2bb8a2b8
Lease-until: 2026-12-24 15:42 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 14:57 +0700
Branch: claude/tech-room-1224
Last commit: -
Plan: -

## Goal
A separate page for the technician side; the command room is for the organizer (user 2026-12-24: "ฝั่ง technician ควรมีแยกอีกอันไหม").

## Requirements and decisions
- 2026-12-24, project thread: Claude proposed boards/robots and IPs, camera and port holders, latest errors, buttons to Lab Test and AI work. Coordinator said to build it; no user message was attached, so the PR stays a draft until the user looks.

## Doing now
Page apps/room/tech.html + main_python/tech_room.py; checked by qc/checks/check_command_room.py and web_look.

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
