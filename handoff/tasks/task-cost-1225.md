# Measure tokens and code per merged pull request

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 11:00 +0700
Branch: claude/task-cost-1225
Last commit: -
Plan: tools/task_cost.py + check

## Goal
Compare real work before and after a rule change.

## Requirements and decisions
- 2026-12-25, user (project chat): measure more, on the real work we do, including big tasks.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/task_cost.py`, `qc/checks/check_task_cost.py` | new | done | check_task_cost | uncommitted |
| `docs/systems.json`, `docs/systems/` | owner of the tool | done | check_systems | uncommitted |
| `docs/experiments/experiment-records.md`, `docs/changelog/`, `docs/CHANGELOG.md` | baseline and record | done | QC --changed | uncommitted |

## Next
1. QC, PR. Run again after 50 more merged PRs.

## Blocked
nothing
