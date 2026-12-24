# AI Watch starts queued work whose branch does not exist yet

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 19:42 +0700
Branch: claude/queue-new-branch-1224
Last commit:
Plan:

## Goal
A task that is queued starts by itself. Today a queued task whose branch does not exist fails every time
with `WORKTREE_ERROR ... not found locally or on origin`, and nobody makes the branch.

## Requirements and decisions
- 2026-12-24 (man, project thread): finish all unfinished work, let the AIs carry on by themselves.
- 2026-12-24 15:40 (AI Watch log): two tasks from the old list failed this way until their branches were pushed by hand.
- A task that already has commits and lost its branch must never be restarted from nothing.
- A new branch must never push to main.

## Doing now
Plan (3 code files, small, but AI Watch is a risky path):
1. `tools/limitwatch/worktrees.py`: `ensure_worktree(..., start=None)`. With `start` and no such branch anywhere, make the branch from `start` without tracking it.
2. `tools/limitwatch/lease_dispatch.py`: pass `start="origin/main"` only when the task is queued, has no owner and has no `Last commit`. Write the queued task file into the new worktree when main does not have it.
3. `qc/checks/check_ai_failover.py`: a real git test for both cases, and that main never moves.
4. `tools/handoff.py`: `_send` passes `create=not a.dry_run`, so a dry run only looks. Checked by check_handoff_live and check_handoff_split.
5. `tools/handoff_live.py`: `resolve_copy` lets the claim on the task's own branch win over never-started queued text of the same minute. Two owners, a pause or another branch stay "unsure".
6. `tools/handoff.py`: `_send` makes the branch only after every refusal check, right before the claim. `cmd_pause` pauses the queued file itself when there is no branch yet.
7. `tools/limitwatch/lease_dispatch.py`: when the first claim cannot be committed or pushed, `_undo_start` removes the branch and worktree this run just made, only if they hold nothing but the task text.
Risk: a branch name typed wrong makes a new branch instead of an error. Accepted: the worktree holds only main plus the task, and nothing is lost.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/limitwatch/worktrees.py` | make a missing branch from `start` | done | check_ai_failover 85 passed, 0 failed | this branch |
| `tools/limitwatch/lease_dispatch.py` | only for never-started queued tasks | done | check_ai_failover 85 passed, 0 failed | this branch |
| `qc/checks/check_ai_failover.py` | 16 new assertions | done | check_ai_failover 85 passed, 0 failed | this branch |
| `tools/handoff_live.py` | a claim wins over queued text of the same minute | done | check_ai_failover 85, check_handoff_live 51, 0 failed | this branch |
| `tools/handoff.py` | a dry run or a refused send only looks; pause without a branch | done | check_handoff_live 51, check_handoff_split 15, 0 failed | this branch |
| `docs/changelog/entries/2026-12-24-queue-new-branch.md` | change log | done | changelog build | this branch |

## Next
1. Second AI review, `--changed` QC, pull request, merge, close this file.

## Blocked
- nothing

## Plan review
- Round 1, claude: CHANGES
  - Round 1 is still not answered: `## Plan review` has no replies, and the code has not changed for any of its points.
  - `handoff.py:210` (`cmd_pause`), `handoff.py:568` (`_send`, before the dry-run return at line 577) and `handoff.py:765` (`brief_cmd`) still call `_resolve_task_target` with no flag. So pause, `send --dry-run` and `brief` can each make a branch and worktree for a never-started queued task. Fix: add a `create=False` parameter. Only the real dispatch paths in `lease_dispatch.py` should pass `create=True`.
  - `lease_dispatch.py:234` writes the queued copy only when `not task_path.is_file()`. If `origin/main` already has an older copy of the task file, the new branch keeps that stale copy. `_claim_and_push` then commits it, because `_queued_copy` returns `local` when `Branch:` differs. Fix: write the queued copy every time the branch was just made from `start`.
  - `ensure_worktree` gives the caller no way to know it just made the branch, so the fix above has nothing to test. Fix: return a "created" flag, or have the caller check whether the branch existed before the call.
  - `check_ai_failover.py` still has none of the three tests from round 1: an old file on main edited before queueing, pause or `send --dry-run` making no branch, and the same-minute `Updated` clash.
  - (a fresh chat of the writer's own AI: no other one was free)
- Replies to round 1:
  - Looking makes no branch: `_resolve_task_target(create=False)` is the default. Only `auto_dispatch` and a real `send` pass `create`; pause, `brief` and `send --dry-run` do not. Tested.
  - A just-made branch always gets the queued text, also when main holds an older copy. Tested.
  - The caller now checks `branch_known` before the worktree is made.
  - Two copies with the same newest minute but a different Queue or owner stay "unsure" (`handoff_live.resolve_copy`): the watcher reports them and starts nothing. That guard is old, on purpose, and not changed here. `queue` stamps a new `Updated`.
Plan decision: claude - accept points 1 to 3 and their tests, keep the same-minute guard, because starting on a guess is worse than waiting for the next edit
- Round 2, gemini: CHANGES
  - Same-minute `UNSURE` lockout (Round 1 missed this self-inflicted case): `cmd_queue` stamps `Updated` (`%Y-%m-%d %H:%M`) in `main` and starts the watcher; when `auto_dispatch` or `send` copies and claims it in the same minute, `main` (unclaimed) and the new branch (claimed) tie at the newest minute, so `handoff_live.py` `resolve_copy` permanently breaks `check`/`renew`/`release` (`_truth`), `pause`, and later ticks. Fix: advance claim's `Updated` past the copied minute (or update/clear the source copy) and verify `discover_tasks`/`truth` right after `auto_dispatch(now)`.
  - `handoff.py` `_send` calls `_resolve_task_target(..., create=not a.dry_run)` at line 569 before checking `unsure`, `is_done`, `tier`, `_need_plan`, disabled/unknown `--agent`, and free capacity (and `_never_started` ignores `Status: done`/`blocked`), so a refused `send` still creates a branch, worktree, and uncommitted task file. Defer creation until after validation, right before `_claim_and_push`.
  - `handoff.py` `cmd_pause` cannot pause a queued branchless task: `_resolve_task_target` (`create=False`) returns `None` and exits `pause refused: task worktree unavailable`, leaving `Queue: auto` in `main` for AI Watch to dispatch. Pause `copy["path"]` when `_never_started` and the branch does not exist yet.
  - `lease_dispatch.py` leaves a local branch and dirty worktree if `_claim_and_push` fails (`commit`/`push refused`) right after `made=True`; on the next tick `branch_known` is `True` (`made=False`) and `_queued_copy` (`lease_dispatch.py`) ignores newer `main` edits as `HANDS_OFF` because `task_path` is dirty.
  - `check_ai_failover.py` only calls `_resolve_task_target` directly; add tests for `handoff.send_cmd` (`--dry-run` and refused `send`), `handoff.cmd_pause` on a branchless queued task, and `discover_tasks`/`HL.truth` immediately after same-minute `auto_dispatch(now)`.
- Replies to round 2:
  - Same minute: fixed in `resolve_copy` (point 5). This replaces the round 1 decision to leave it alone. Tested right after `auto_dispatch` in the same minute.
  - `send` that is refused makes nothing (point 6). `_never_started` also needs `Status: doing`. Tested with `--dry-run` and an unknown AI.
  - Pause works without a branch (point 6). Tested.
  - A failed first claim leaves no branch or worktree (point 7). Tested with a push that really fails, and the next send then starts.
- Diff review by gemini, 2026-12-24 19:45: CHANGES, two points, both right and fixed:
  - Every refused claim removes the branch made for it, not only a failed commit or push. Only "lock held" keeps it: another program is claiming it. A claimed task is never undone. A task that waits for anything is skipped before a branch is made. Tested with a refused claim.
  - `send` works for queued work that is only on origin/main. Tested.
Plan decision: claude - accept all five points of round 2, because each one was confirmed in the code and has a test now
