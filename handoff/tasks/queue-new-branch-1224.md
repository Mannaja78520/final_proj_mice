# AI Watch starts queued work whose branch does not exist yet

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 15:47 +0700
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
Risk: a branch name typed wrong makes a new branch instead of an error. Accepted: the worktree holds only main plus the task, and nothing is lost.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/limitwatch/worktrees.py` | make a missing branch from `start` | done | check_ai_failover 73 passed, 0 failed | this branch |
| `tools/limitwatch/lease_dispatch.py` | only for never-started queued tasks | done | check_ai_failover 73 passed, 0 failed | this branch |
| `qc/checks/check_ai_failover.py` | 4 new assertions | done | check_ai_failover 73 passed, 0 failed | this branch |
| `docs/changelog/entries/2026-12-24-queue-new-branch.md` | change log | done | changelog build | this branch |

## Next
1. Second AI review, `--changed` QC, pull request, merge, close this file.

## Blocked
- nothing
