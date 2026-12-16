# Prize machines: 100-trial test page on a simulated board

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-16 17:20 +0700
Branch: claude/gacha-trial100-1216
Last commit: -
Plan: -

## Goal
"เอาแบบทดลอง 100 ครั้งให้หน่อยทำเป็นสเตปแล้วกดเปิดเทสจากเว็บได้ให้เห็นว่าเป็นแบบไหนสลับๆกันไปได้ไม่ได้มีของไม่มีของอะไรต่างๆอะ"

## Requirements and decisions
- 2026-12-16 user, project thread: 100 tries, step by step, started from the web page, mixed outcomes. Simulated machines allowed, labelled as simulated. Raw results kept.

## Doing now
Tab `trial` in apps/gacha + POST /api/gacha/trial + main_python/gacha_trial.py; QC, browser try, PR.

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
