# AI Watch records Claude 5h/weekly usage history

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:quota
Conversation:
Lease-until: 2026-12-11 15:33 +0700
Status: doing
Updated: 2026-12-11 14:48 +0700
Branch: claude/claude-quota-history-1211
Last commit: -
Plan: -

## Goal
ให้ AI Watch บันทึก % การใช้ Claude (5h/weekly) ย้อนหลัง จะได้เห็นว่า weekly กินเร็วช่วงไหน (user 2026-12-11)

## Doing now
quota.py reader kind claude_usage (claude -p /usage, 0 tokens); append-only quota_history.jsonl in calibration.py; config claude usage; checks in check_ai_calibration.py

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
