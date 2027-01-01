# Fix broken picture on watch.html and button names in the Thai camera guide

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2027-01-01 20:40
Left: QC, draft PR, review, merge
ETA-why: QC lock queue with other worktrees
Tier: normal
Kind: project
Conversation:
Lease-until: 2027-01-01 20:38 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 19:53 +0700
Branch: claude/camera-leftovers
Last commit: -
Plan: -

## Goal
Fix two leftovers of the camera page: broken picture icon on watch.html, and English button names in the Thai camera guide.

## Requirements and decisions
- 2027-01-01, project thread: the coordinator asked for both leftovers in one small PR.

## Doing now
apps/camera/watch.html: hide the picture when no camera is chosen or the stream fails, add a link back.
apps/camera/help/th.html: use the Thai button names; update the same keys in shared/web/lang/help/en.json, ja.json, zh.json.
Check: headless screenshots at 390 and 1280, changed-file QC, review by another AI.
Plan decision: small fix, no separate plan.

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
