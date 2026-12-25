# Show expected finish time and why late on the board

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:flow-eta-1225
ETA: 2026-12-26 01:00-01:30
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-26 00:13 +0700
Branch: claude/eta-board-1225
Last commit: 23ee19e0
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
7. tools/handoff_fields.py: refuse a badly written ETA line; qc/checks/check_handoff_live.py: board LATE and order (both from plan review round 1).
Then QC, PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 644c083a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | - | modified | not run | 6afe694c |
| `AI_RULES.md` | - | modified | not run | 6afe694c |
| `CLAUDE.md` | - | modified | not run | 6afe694c |
| `GEMINI.md` | - | modified | not run | 6afe694c |
| `config/handoff_fields.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | 6afe694c |
| `docs/ai_rules/workflow_plan_qc.md` | - | modified | not run | 6afe694c |
| `docs/changelog/entries/2026-12-25-eta-on-board.md` | - | added | not run | 23ee19e0 |
| `docs/systems/hub-apps.md` | - | modified | not run | 6afe694c |
| `main_python/ai_status.py` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_report.py` | - | modified | not run | uncommitted |
| `qc/checks/check_handoff_live.py` | - | modified | not run | uncommitted |
| `tools/ai_report.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | 6afe694c |
| `tools/handoff_fields.py` | - | modified | not run | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |
| `tools/shared_rules/checked.txt` | - | modified | not run | 6afe694c |
| `tools/shared_rules/friend_rules.md` | - | modified | not run | 6afe694c |
| `tools/shared_rules/prasan_AGENTS.md` | - | modified | not run | 6afe694c |

## Done
- Written, committed; QC on PC (changed checks).

## Next
1. Push, open PR with label auto-merge, follow CI.

## Blocked
- nothing

- QC note: check_changelog failed twice. Real error: "delete or fill the Problem: placeholder". Wrong idea: an earlier sed had removed all placeholder lines. Fix: delete that line and git add the entry.

## Plan review
- Round 1, gemini: CHANGES
  - [tools/handoff_live.py](file:///E:/final_proj/MICE/worktrees/eta-board/tools/handoff_live.py) (`digest`): `if overdue and live and not late:` suppresses `LATE` in `PROBLEMS` on any second missed ETA, because `cmd_eta` keeps prior reasons in `Late:` forever; flag whenever `overdue and live` (or when `Late:` does not cite the current `ETA`).
  - [main_python/ai_status.py](file:///E:/final_proj/MICE/worktrees/eta-board/main_python/ai_status.py) (`eta_end`): unanchored `re.match` with optional range/zone groups silently parses `"2026-12-26 01:00 UTC"` as `+07:00` (7h off, unlike `_updated`) and truncates `"2026-12-26 01:00 - 2026-12-26 03:00"` or `"01:00 to 03:00"` to `01:00` instead of rejecting them in `cmd_eta`; anchor with `\s*$` and support `UTC`/`Z`.
  - [qc/checks/check_ai_report.py](file:///E:/final_proj/MICE/worktrees/eta-board/qc/checks/check_ai_report.py): plan item 3 says it checks `tools/handoff_live.py`, but neither `check_ai_report.py` nor `check_handoff_live.py` tests board ETA/LATE/`PROBLEMS` output, and no test runs `AiStatus.read_task()` on a file with `ETA:`/`Late:` (only a synthetic dict is passed to `ai_report.text`).
  - [tools/handoff_live.py](file:///E:/final_proj/MICE/worktrees/eta-board/tools/handoff_live.py) (`digest`) and [tools/ai_report.py](file:///E:/final_proj/MICE/worktrees/eta-board/tools/ai_report.py) (`report`): `queued` rows omit ETA/LATE/why completely, and neither `working` on the board nor `ai_report` sorts overdue tasks first despite the requirement ("waiting-for-you and late on top").
  - [config/handoff_fields.json](file:///E:/final_proj/MICE/worktrees/eta-board/config/handoff_fields.json) and [tools/handoff_fields.py](file:///E:/final_proj/MICE/worktrees/eta-board/tools/handoff_fields.py) (`_good`): `"ETA": {}` has no format validation, so a hand-edited bad `ETA:` passes `check_handoff_fields` and silently returns `None` (never overdue) in `eta_end()`.

- Round 1 answer (claude): all five points were right and are fixed, with checks: LATE stays for every passed time; the time line must match fully (Z and UTC read); board and report checked from a real task file; late work on top and queued rows show ETA; a bad ETA line fails the field check.
- Round 2, gemini: APPROVE
  - All five Round 1 findings are fixed and covered by tests: anchored `eta_end` with `Z`/`UTC` in [ai_status.py](file:///E:/final_proj/MICE/worktrees/eta-board/main_python/ai_status.py), ETA validation in [handoff_fields.py](file:///E:/final_proj/MICE/worktrees/eta-board/tools/handoff_fields.py) and [handoff_fields.json](file:///E:/final_proj/MICE/worktrees/eta-board/config/handoff_fields.json), persistent `LATE` problems and late-first ordering in [handoff_live.py](file:///E:/final_proj/MICE/worktrees/eta-board/tools/handoff_live.py) and [ai_report.py](file:///E:/final_proj/MICE/worktrees/eta-board/tools/ai_report.py), plus real-file and board assertions in [check_ai_report.py](file:///E:/final_proj/MICE/worktrees/eta-board/qc/checks/check_ai_report.py) and [check_handoff_live.py](file:///E:/final_proj/MICE/worktrees/eta-board/qc/checks/check_handoff_live.py).
  - Checked callers ([status.js](file:///E:/final_proj/MICE/worktrees/eta-board/apps/ai-status/status.js), [command_room.py](file:///E:/final_proj/MICE/worktrees/eta-board/main_python/command_room.py), [check_ai_status.py](file:///E:/final_proj/MICE/worktrees/eta-board/qc/checks/check_ai_status.py), [hub-apps.md](file:///E:/final_proj/MICE/worktrees/eta-board/docs/systems/hub-apps.md)), rules, shared rules, and changelog (`Late plan:` present): no broken contracts, missed callers, or data-loss risks found.
  - Minor non-blocking notes: run `handoff.py sync` before push so `## File status` in [eta-board-1225.md](file:///E:/final_proj/MICE/worktrees/eta-board/handoff/tasks/eta-board-1225.md) includes the Round 1 files, and `queued` rows in [handoff_live.py](file:///E:/final_proj/MICE/worktrees/eta-board/tools/handoff_live.py#L778-L780) still omit `| why:` when a late task is yielded.
