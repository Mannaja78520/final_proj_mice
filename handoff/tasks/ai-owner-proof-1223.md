# Take over a task only when its AI is proven stopped

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation: ai-audit-fix-1223
Lease-until: 2026-12-23 13:38 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 12:53 +0700
Branch: claude/ai-owner-proof-1223
Last commit: -
Plan: -

## Goal
Fix the ten findings of the AI teamwork audit. This task: items 1 to 3 (takeover with proof, one gate for direct dispatch, honest availability).

## Requirements and decisions
- 2026-12-23, user (project thread): fix all ten audit items to the end, shared rules and config included.
- Item 1: a task moves to another worker only when the former process is proven gone; unclear stays with the owner.
- Item 2: direct Codex and Gemini dispatch obeys pause, lease and tier like AI Watch.
- Item 3: a ping timeout is "unknown", not "unavailable"; use the real quota when it can be read.
- Kind: rules tasks are never taken over by themselves (rule of 2026-12-21).

## Doing now
Items 2 and 3: gate in codex_dispatch.py / gemini_dispatch.py, then pinger status.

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
