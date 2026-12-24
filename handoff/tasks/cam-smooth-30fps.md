# Shared camera: 30 fps and 50 Hz anti-flicker

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 20:45 +0700
Branch: claude/cam-smooth
Last commit: -
Plan: -

## Goal
Shared camera is not smooth (OBS does better) and shows grey bands like a power dip (user 2026-12-24).

## Requirements and decisions
- 2026-12-24 (chat): smooth like OBS, 30 fps when the camera can; fix the grey bands. FHD Camera only for tests; do not restart the running hub while gacha is being tested.

## Doing now
Open the PR; verify on the real camera after the main hub restarts.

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
