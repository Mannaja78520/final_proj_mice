# A task queued from the main folder gets its own branch

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 20:09 +0700
Branch: claude/queue-own-branch-1224
Last commit: -
Plan: -

## Goal
A task that a person or an AI writes in the main folder and queues must start by itself.

## Requirements and decisions
- 2026-12-24 (man, project thread): finish all unfinished work, test everything, let the AIs carry on by themselves.
- 2026-12-24 20:05 (AI Watch log): `SKIP_MAIN web-jump-rest-1224: refusing to run job on main`. The guard is right and stays.

## Doing now
Plan (one code file and its check):
1. `tools/handoff.py`: `queue`, and `send` when no AI is free, write `Branch: claude/<task>` (the same name rule as `split`) when the task says main and never started. When that branch already exists it refuses, because the work may belong to somebody.
2. `tools/handoff.py`: `send` refuses when the only folder it found is on main. Before, it could start an AI there.
3. `qc/checks/check_ai_failover.py`: five new assertions with real git folders.
`new` keeps writing `Branch: main`, because the person may still take the task into a worktree of their own.
Risk: a task that a person works on by hand on another branch, but whose file still says main, gets a new branch when it is queued. Only never-started tasks (no owner, no commit) are changed.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/handoff.py` | own branch at queue; no start on main | done | check_ai_failover 92, check_plan_first 76, 0 failed | this branch |
| `qc/checks/check_ai_failover.py` | five new assertions | done | check_ai_failover 92, 0 failed | this branch |
| `docs/changelog/entries/2026-12-24-queue-own-branch.md` | change log | done | changelog build | this branch |

## Next
1. Second AI review, `--changed` QC, pull request, merge, close this file.

## Blocked
- nothing
