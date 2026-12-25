# Before a dispatch, check the AI's quota can hold a round of this task

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation: quota-thread
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 02:38 +0700
Branch: claude/quota-fits-task-1225
Last commit: f24ed4bd
Plan: -

## Goal
Before AI Watch sends a queued task, check that the AI's remaining quota can hold a usual round (user 2026-12-25).

## Requirements and decisions
- 2026-12-25 project thread, user: look through and adjust the existing quota reader and dispatcher to judge work by tokens.
- Already present, kept as is: percent and reset readers, token records per round, token-to-percent calibration, quota-surplus ranking.
- Unknown tokens or calibration never blocks; a window with 90% or more left takes any round; one-shot and explicit send are a person's order.

## Doing now
PR 697 open with auto-merge. 2026-12-25 a second chat merged main into the branch and added this plan (CI failed on the missing plan).
- `tools/limitwatch/token_budget.py`, `tools/limitwatch/calibration.py`: estimate what a usual round of the task costs; checked by `qc/checks/check_quota_share.py`.
- `tools/limitwatch/share.py`, `tools/limitwatch/lease_dispatch.py`: skip an AI whose quota cannot hold that round; checked by `qc/checks/check_quota_share.py`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 5ae243f1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | f24ed4bd |
| `docs/changelog/entries/2026-12-25-quota-fits-task.md` | - | added | not run | f24ed4bd |
| `qc/checks/check_quota_share.py` | - | modified | not run | f24ed4bd |
| `tools/limitwatch/calibration.py` | - | modified | not run | f24ed4bd |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | f24ed4bd |
| `tools/limitwatch/share.py` | - | modified | not run | f24ed4bd |
| `tools/limitwatch/token_budget.py` | - | modified | not run | f24ed4bd |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- PR 697; related checks 296 passed, 0 failed. A live dispatch was not run.

## Next
1. When PR 697 merges, delete this task file (handoff.py tidy).

## Blocked
- nothing
