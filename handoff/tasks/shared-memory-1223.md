# One memory every AI sees; old rules are reported at the start

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-23 18:38 +0700
Branch: claude/shared-memory-1223
Last commit: -
Plan: -

## Goal
Every AI on this PC sees the same durable facts, private ones stay off the public repo, and a session is told at its start when its rules are older than origin/main.

## Requirements and decisions
- User 2026-12-23 (project thread): fix all 10 points of the approved AI teamwork plan. This task is point 8: shared facts, private data kept out, freshness and rule version at session start.
- Decision 2026-12-23: read Claude's own notes in place instead of copying them (copies would go stale). Private facts go to `.local/shared_memory` with `add --pc`.
- Five public facts were moved from Claude's notes without addresses, device ids or personal paths.

## Doing now
Code, checks and rule texts are written. Running --changed QC, then PR.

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
