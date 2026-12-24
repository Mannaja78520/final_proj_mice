# Two guest cards both say Photobooth: show Photobooth APOE when both booths are listed

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: simple
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 07:10 +0700
Branch: claude/booth-card-names-1224
Last commit: -
Plan: -

## Goal
Guest screen on the NUC showed two cards named Photobooth with one icon. Give the APOE card a different name, or hide one.

## Requirements and decisions
- 2026-12-24, relayed by the project coordinator from the NUC thread: rename the APOE card or hide one.
- 2026-12-04 (#368) named that card Photobooth on purpose, so it keeps that name when it is the only booth.

## Doing now
PR open, waiting for CI and auto-merge.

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
