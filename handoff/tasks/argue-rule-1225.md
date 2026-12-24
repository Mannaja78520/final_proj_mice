# Argue before doing; no objection means it can be done

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 02:22 +0700
Branch: claude/close-done-1225
Last commit: 075797e9
Plan: -

## Goal
Every AI, in every task, objects with a reason when a request is wrong or cannot be done. No objection means "this can be done".

## Requirements and decisions
- 2026-12-25 02:20 (user, project chat): "ทุกงานถ้านี่บอกไม่ดีก็โต้ได้นะไม่มีโต้นี่ถือว่าทำได้แล้วนะ". For every task: argue when the request is not good; no argument means the user takes it as possible.
- Merge it into the existing rule, no second rule. Send it to the related repos too.

## Doing now
Plan (one PR, text only):
1. Widen the existing "Disagree honestly" rule in `docs/ai_rules/start_here.md` and `docs/ai_rules/brief_style.md`; `python tools/build_ai_rules.py` writes `AI_RULES.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `tools/ai_brief.txt`.
2. The friend and Prasan rule files have no such rule: add one line to `tools/shared_rules/friend_rules.md` and `tools/shared_rules/prasan_AGENTS.md`, then `python tools/share_rules.py confirm` writes `tools/shared_rules/checked.txt`.
3. Same PR closes three finished task files (PR 689, 693, 695): `docs/archive/tasks_done.md`.
4. Change log. After the merge the sender opens the pull requests in the other repos.

Risk: AIs argue about small things. The rule says the doubt comes with a reason and a better option, then the user's decision is followed.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 5ae243f1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | - | modified | not run | 075797e9 |
| `AI_RULES.md` | - | modified | not run | 075797e9 |
| `CLAUDE.md` | - | modified | not run | 075797e9 |
| `GEMINI.md` | - | modified | not run | 075797e9 |
| `docs/CHANGELOG.md` | - | modified | not run | 075797e9 |
| `docs/ai_rules/brief_style.md` | - | modified | not run | 075797e9 |
| `docs/ai_rules/start_here.md` | - | modified | not run | 075797e9 |
| `docs/archive/tasks_done.md` | - | modified | not run | 6c4427c2 |
| `docs/changelog/entries/2026-12-25-argue-rule.md` | - | added | not run | 075797e9 |
| `handoff/tasks/board-login-1224.md` | - | deleted | not run | 6c4427c2 |
| `handoff/tasks/qc-holiday-theme-1225.md` | - | deleted | not run | 6c4427c2 |
| `handoff/tasks/queue-own-branch-1224.md` | - | deleted | not run | 6c4427c2 |
| `tools/ai_brief.txt` | - | modified | not run | 075797e9 |
| `tools/shared_rules/checked.txt` | - | modified | not run | 075797e9 |
| `tools/shared_rules/friend_rules.md` | - | modified | not run | 075797e9 |
| `tools/shared_rules/prasan_AGENTS.md` | - | modified | not run | 075797e9 |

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
