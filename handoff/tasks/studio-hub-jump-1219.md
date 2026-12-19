# Studio page jump on load

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-19 11:36 +0700
Branch: claude/laptop-studio-hub-1219
Last commit: -
Plan: -

## Goal
Fix Studio (and look at Hub) layout shift on load; test on the laptop only, not the NUC (user 2026-12-19).

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
Opening the PR (CSS/JS fixes done, QC next).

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
- Studio CLS 360px 0.40->0.08, 768 0.10->0.07, 1440 0.25->0.05 (agent-browser vitals). Hub unchanged (first-run hint banner arrives late on a logged-out first visit).

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
