# Show expected finish time and why late on the board

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:flow-eta-1225
ETA: 2026-12-26 00:15-00:45
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 23:36 +0700
Branch: claude/eta-board-1225
Last commit: 86a90488
Plan: -

## Goal
User 2026-12-25: every piece of work shows when it is expected to finish; put it on the board too, with why it is not finished after the time passed.

## Requirements and decisions
- ETA on all AI work, shown on the board; past the time show why and a new time (user, 2026-12-25, project thread).
- "Board" read as the AI task board (handoff.py board) and Prasan's AI report tab.
- Example picture from user 2026-12-25: waiting-for-you and late on top; drag view is Prasan work (separate PR).

## Doing now
`handoff.py eta`, ETA/Late header fields, board and AI report show them, rule added. Running QC, then PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 86a90488

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | - | modified | not run | uncommitted |
| `AI_RULES.md` | - | modified | not run | uncommitted |
| `CLAUDE.md` | - | modified | not run | uncommitted |
| `GEMINI.md` | - | modified | not run | uncommitted |
| `config/handoff_fields.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/ai_rules/workflow_plan_qc.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-25-eta-on-board.md` | - | added | not run | uncommitted |
| `handoff/TEMPLATE.md` | - | modified | not run | uncommitted |
| `main_python/ai_status.py` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_report.py` | - | modified | not run | uncommitted |
| `tools/ai_report.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |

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

- QC note: check_changelog failed twice. Real error: "delete or fill the Problem: placeholder". Wrong idea: an earlier sed had removed all placeholder lines. Fix: delete that line and git add the entry.
