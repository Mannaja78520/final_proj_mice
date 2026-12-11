# ai_watch owns completion: progress check, resend, near-limit handoff, resume

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:ai-watch-completion
Conversation: claude-thread-completion
Lease-until: 2026-12-11 15:04 +0700
Status: doing
Updated: 2026-12-11 14:19 +0700
Branch: claude/ai-watch-completion-1211
Last commit: -
Plan: -

## Goal
User 2026-12-11: work continues across AIs with no human step: ai_watch holds the job, checks it is finished, resends when there is no progress, hands over before a limit, resumes after the reset; 3 AIs in parallel must really work.

## Doing now
Add tools/limitwatch/completion.py (progress, stall kill, near-limit handoff, resend); fix lease_dispatch._launch (claude not on PATH, claude output lost), handoff.py send (wrong folder), legacy gemini argv (CLI has no auth).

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
