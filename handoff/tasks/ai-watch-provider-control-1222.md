# Per-provider AI Watch routing controls

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Kind: rules
Tier: hard
Conversation: rules-provider-control
Lease-until: 2026-12-22 10:52 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 10:07 +0700
Branch: codex/ai-watch-provider-control-1222
Last commit: -
Plan: -

## Goal
Add local persistent ON/OFF control by AI provider. Reserve Codex/GPT for user-directed rules work now; keep hard project work eligible on enabled capable providers.

## Requirements and decisions
- 2026-12-22 user chat: stop other managed GPT work now; allow independent provider ON/OFF controls and user-directed choice; keep difficult project tasks progressing on eligible enabled AI. Disabled provider cannot be dispatched, resumed or pinged by AI Watch. Existing managed jobs preserve work before transferring; direct user sessions remain under user control. Local preferences shared across worktrees.

## Doing now
Inspect routing and legacy resume entry points; add local switches and checks, then apply Codex OFF and verify worker/board evidence. Avoid UI expansion and extra model calls unless required.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: f929a2c56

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

