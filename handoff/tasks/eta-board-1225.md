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
1. main_python/ai_status.py: parse ETA, flag overdue; checked by qc/checks/check_ai_report.py.
2. tools/handoff.py: `eta` command that wants a reason once the old time passed; config/handoff_fields.json: ETA and Late fields.
3. tools/ai_report.py and tools/handoff_live.py: show ETA, LATE and why on report and board; same check file.
4. docs/ai_rules/workflow_plan_qc.md: finish-time rule; AI_RULES.md, AGENTS.md, CLAUDE.md, GEMINI.md built from it.
5. tools/shared_rules/friend_rules.md, tools/shared_rules/prasan_AGENTS.md, tools/shared_rules/checked.txt: same rule for other repos, confirmed with share_rules.py.
6. docs/CHANGELOG.md, docs/changelog/entries/2026-12-25-eta-on-board.md, docs/systems/hub-apps.md: built by tools.
Then QC, PR.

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


## Done
- Written, committed; QC on PC (changed checks).

## Next
1. Push, open PR with label auto-merge, follow CI.

## Blocked
- nothing

- QC note: check_changelog failed twice. Real error: "delete or fill the Problem: placeholder". Wrong idea: an earlier sed had removed all placeholder lines. Fix: delete that line and git add the entry.
