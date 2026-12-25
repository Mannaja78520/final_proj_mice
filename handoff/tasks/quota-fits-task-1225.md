# Before a dispatch, check the AI's quota can hold a round of this task

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: normal
Kind: project
Conversation: camera-thread-1225
Lease-until: 2026-12-25 08:29 +0700
Status: doing
Waiting-for:
Updated: 2026-12-25 07:44 +0700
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
- After plan review round 1: `tools/limitwatch/completion.py`, `tools/limitwatch/review_gate.py` use the same check for follow-up and review rounds (a one-shot order is exempt); rounds started in one pass are subtracted before the next one; tests run the real estimate from files.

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

## Plan review
- Round 1, gemini: CHANGES
  - Missed callers: `tools/limitwatch/lease_dispatch.py:950,976-985` only checks `share.fits()` on first `auto_dispatch`; once tracked in `auto_jobs`, all follow-up rounds (`WAKE`, `HANDOFF`, `FAILOVER`, `RESEND`, `REPAIR_PR`) go through `tools/limitwatch/completion.py:845-847` (`_free`), and `lease_dispatch.py:595,633,705` (`_try_reassign`, `_try_return`, `fresh_resume_board`) also skip it — check `share.fits()` in those paths too (keeping `One-shot` exempt).
  - Missing tests: `qc/checks/check_quota_share.py:446-451` monkey-patches `disp.round_need`, so `tools/limitwatch/lease_dispatch.py:849-856` (`round_need`) and `tools/limitwatch/calibration.py:390-395` (`tokens_per_percent`) are never executed by QC, and neither `One-shot` bypass (`lease_dispatch.py:976`) nor multi-window blocking (`5h` fits, `week` fails) is tested — add an unpatched check using temp `token_usage.jsonl` and `calibration.json`.
  - Same-tick over-commitment: `tools/limitwatch/lease_dispatch.py:928,976-999` reads `quotas` once before the loop and never subtracts `need` of tasks already dispatched in that pass, so `max_parallel > 1` AIs (`codex`, `gemini`) can launch multiple rounds onto quota that only holds one — track reserved percent per `(agent, window)` across the loop.
  - Simpler/faster I/O: `tools/limitwatch/lease_dispatch.py:849-856` re-reads `token_usage.jsonl`, calibration config/state, and `ai_promos.json` on every `(task, agent)` pair; read the rows and build one `QuotaCalibrator` once per pass instead.
- Round 2, gemini: CHANGES
  - Missed caller breaks requirement: [handoff.py:663](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/tools/handoff.py#L663) calls `has_capacity()` with default `check_round=True` ([lease_dispatch.py:827-849](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/tools/limitwatch/lease_dispatch.py#L827-L849)), blocking explicit `handoff.py send` (with the misleading `"quota-weighted parallel capacity reached"` message) despite the requirement that explicit send is a person's order; pass `check_round=False` there and include it in the plan.
  - `hold_round` silently no-ops outside `tick`/`auto_dispatch`: [lease_dispatch.py:883-885](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/tools/limitwatch/lease_dispatch.py#L883-L885) exits when `not self._quotas`, but `fresh_resume_board` ([lease_dispatch.py:706](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/tools/limitwatch/lease_dispatch.py#L706)) and `check_auto_jobs` ([lease_dispatch.py:893-895](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/tools/limitwatch/lease_dispatch.py#L893-L895)) never set `self._quotas`, disabling same-pass reservation; set `self._quotas = quotas` there or drop the `not self._quotas` guard.
  - Next-tick over-commitment: `_pass(now)` ([lease_dispatch.py:873-888](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/tools/limitwatch/lease_dispatch.py#L873-L888)) clears `held` on the next poll (60s via `job_poll_seconds` in [ai_watch.py:130](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/tools/ai_watch.py#L130)), ignoring still-running `active` jobs ([lease_dispatch.py:829-846](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/tools/limitwatch/lease_dispatch.py#L829-L846)) that have not drained quota yet (e.g. `gemini` at 55% left with `budget=4` and 35% `normal` rounds launches a second round 60s later); account for active running rounds instead of only same-timestamp launches.
  - Test still patches calibration and has a false pass: [check_quota_share.py:475-481](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/qc/checks/check_quota_share.py#L475-L481) monkey-patches `QuotaCalibrator.tokens_per_percent`, so [calibration.py:390-395](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/tools/limitwatch/calibration.py#L390-L395) is still untested, and [check_quota_share.py:500-501](file:///E:/final_proj/MICE/mice_system/.staging/quota-fits-task-1225/qc/checks/check_quota_share.py#L500-L501) (`later`) runs unpatched without a `calibration.json`, getting `need={}` and passing vacuously; write a real `.local/ai_watch/calibration.json`, remove the patch, and also assert `not disp.round_fits(..., quota(15.0, 50.0), later)`.
Plan decision: claude - go on after fixing round 2 points 1, 2 and 4 (`tools/handoff.py` send is exempt; rounds are reserved without a stored quota reading; the test reads a real calibration.json).
Point 3 is not done: a running round already shows in each new quota reading, so subtracting its full size again would count it twice and could stall the queue; max_parallel and the quota budget still limit running rounds.
