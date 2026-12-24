# Before a dispatch, check the AI's quota can hold a round of this task

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: quota-thread
Lease-until: 2026-12-25 03:10 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 02:35 +0700
Branch: claude/quota-fits-task-1225
Last commit: 5ae243f1
Plan: -

## Goal
Before AI Watch sends a queued task, check that the AI's remaining quota can hold a usual round (user 2026-12-25).

## Requirements and decisions
- 2026-12-25 project thread, user: look through and adjust the existing quota reader and dispatcher to judge work by tokens.
- Already present, kept as is: percent and reset readers, token records per round, token-to-percent calibration, quota-surplus ranking.
- Unknown tokens or calibration never blocks; a window with 90% or more left takes any round; one-shot and explicit send are a person's order.

## Doing now
Running python qc/run_qc.py --changed, then commit, push, PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 5ae243f1

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-25-quota-fits-task.md` | - | added | not run | uncommitted |
| `qc/checks/check_quota_share.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/calibration.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/share.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/token_budget.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. Finish QC, sync, commit, push, open PR.

## Blocked
- nothing
