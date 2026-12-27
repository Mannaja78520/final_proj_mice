# Dispatch waits forever: a hard round is estimated above a full 5h window

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Queue: auto
Tier: hard
Kind: project
Conversation: send-20261227182534
Lease-until: 2026-12-27 19:10 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 18:25 +0700
Branch: claude/quota-estimate-1227
Last commit: -
Plan: -

## Goal
AI Watch must not wait forever: PR 744 sat about 15 h because a usual hard round was estimated at 73-128% of a whole Codex 5h window.

## Requirements and decisions
- 2026-12-27, user (project thread): asked whether work splitting and Claude hooks are working well. 2026-12-27, project coordinator (not the user): hand both fixes found by that check to Codex.
- Acceptance: cause proven from real rows (not guessed); an estimate above a full window can no longer block dispatch silently; regression check fails without the fix; changelog entry; local --changed QC green.
- Base on origin/main. Do NOT wait for PR 744 (it is the task this bug blocks) and do not edit its branch or worktree.

## Doing now
Not started.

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
- AI Watch log 2026-12-27 17:34-18:20: WAIT_QUOTA quota-early-reset needs codex 73.7-128.2% of 5h.
- Unproven guess: cached input tokens are counted at full weight (.local/ai_watch/token_usage.jsonl, calibration.json). Prove or reject it first.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. Reproduce the estimate for quota-early-reset from .local/ai_watch data and find which term inflates it.

## Blocked
- nothing
