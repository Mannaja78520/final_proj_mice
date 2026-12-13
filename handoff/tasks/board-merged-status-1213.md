# Live board: a task whose PR merged is not shown as working

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-13 02:32 +0000
Branch: claude/board-merged-status-1213
Last commit: 52f2b432
Plan: -

## Goal
User 2026-12-13 (Thai): the live board shows a task as working although its PR merged (grill-one-round-1212 after PR #477). If confirmed, fix only the status display, test a merged-PR task and a truly running task, separate PR from origin/main with auto-merge. Do not open AI Watch and do not change claim/dispatch (another session owns it).

## Doing now
Nothing: PR open with label auto-merge; GitHub quick-qc + full-qc decide the merge.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 3e84ba14

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | rebuilt by changelog.py | modified | changelog build ok | 52f2b432 |
| `docs/changelog/entries/2026-12-13-board-merged-not-working.md` | change log entry | added | changed QC | 52f2b432 |
| `docs/experiments/experiment-records.md` | QC + replay record | modified | n/a | 52f2b432 |
| `qc/checks/check_handoff_live.py` | merged-task vs running-task cases | modified | check_handoff_live 31/0 (Linux cloud, simulated); 13/3 on unfixed code | 52f2b432 |
| `tools/handoff_live.py` | digest(): merged-PR task not WORKING/running/STALE; mergedAt in query | modified | check_handoff_live 31/0; real-data replay of #477 | 52f2b432 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Repro (real data, script outside repo): origin/main `handoff/tasks/grill-one-round-1212.md` keeps Owner codex, Status doing, Lease-until 09:28 +0700, Updated 08:43; PR #477 (codex/grill-one-round-1212) merged 01:50:49Z = 08:50 +0700. `digest()` at 01:55Z put it in running + WORKING NOW; at 03:30Z it shows `STALE lease ... codex stopped`. Both wrong: the work is merged.
- Cause: tools/handoff_live.py `digest()` judges only the lease (`live_copies`, `Task.lost`); it never looks at merged PRs. `truth()` (check/claim) already refuses merged branches, so only the board display is wrong.
- Also: PR #477 did not delete its task file (HANDOFF rule: delete it in the merging PR), which is what leaves the copy on main.
- `github()` merged nodes had only headRefName/headRefOid; mergedAt added so a later real restart on the same branch name (Updated after the merge, or an open PR with that head) still shows as working.

## Done
- Bug confirmed with the real task file and PR #477 data.
- Fix + QC cases committed; check_handoff_live 31/0 (13/3 on unfixed code); changed QC 276/0 (Linux cloud).

## Next
1. After merge: nothing. Not done here: lease claim/renew and live `handoff.py board` (need GitHub GraphQL, not available in this cloud session).

## Blocked
- nothing. Not testable here: `handoff.py board` live run (this cloud session cannot call GitHub GraphQL).
