# Use current task evidence when a project branch was merged before

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Tier: normal
Kind: rules
Conversation: final-watch-reopened-1222
Lease-until: 2026-12-22 01:04 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 00:19 +0700
Branch: codex/ai-watch-reopened-task-1222
Last commit: -
Plan: ai-watch-reopened-task-1222

## Goal
User 2026-12-21/22: AI Watch must auto-continue authorized project tasks to delivery, without babysitting. Runtime after #592 merged: board queued 1 (deploy-nudge-pause-1221), watcher active=False because historical merged branch is treated as done despite task Status doing/Updated newer than merge. Fix same evidence semantics as board; no unrelated project edits.

## Requirements and decisions
- Approved continuation of the rules overhaul and actual watcher verification. Preserve historical merged PR detection for old completed tasks, recognize newer authorized queued work, and use exact evidence before starting a duplicate worker.

## Doing now
Fix lease_dispatch and handoff_live historical merge evidence plus completion job acceptance. Regression tests for newer queued task and old completed task; scoped changed QC, PR auto-merge then start Watcher.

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
