# A closed send-to-AI pull request stays closed

Owner: claude
Tier: normal
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 00:00 +0700
Branch: claude/report-closed-1224
Last commit: 7c14fa08
Plan: -

## Goal
A person closes a draft-report pull request: AI Watch hands the job to no AI again.

## Requirements and decisions
- 2026-12-24, coordinator for the user: send one real test, close its PR, fix it if an AI picks it up again. User: "do it until finished".
- Result of the real send: draft PR 688, no auto-merge. Closed by the tester; its worker was still running and marked its own task cancelled. A person closing later has no worker, so the code path is what protects it.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| tools/handoff_live.py | read closed PRs | done | check_report_fix 31 passed | 7c14fa08 |
| tools/limitwatch/lease_dispatch.py | closed draft waits for a person | done | check_report_fix 31 passed | 7c14fa08 |
| tools/limitwatch/completion.py | drop a closed job in check() | done | check_report_fix | 8c96e26a |
| tools/limitwatch/watcher.py | closed job is not active work | done | check_report_fix, QC --changed | uncommitted |
| qc/checks/check_report_fix.py | cover closed and reopened | done | 31 passed | 7c14fa08 |
| docs/CHANGELOG.md, docs/changelog/ | record | done | QC --changed | 7c14fa08 |

## Doing now
- tools/handoff_live.py: the live record also reads the last 50 closed pull requests.
- tools/limitwatch/lease_dispatch.py: closed_by_person(branch) = closed draft-report pull request with no open one; the tick (live lease or not), reassign, resume and auto dispatch skip it.
- tools/limitwatch/completion.py: check() drops a closed job that is not running, before repair, rescue, wake or takeover.
- tools/limitwatch/watcher.py: a closed job does not keep AI Watch awake, even with a live lease.
- qc/checks/check_report_fix.py: closed waits, other closed branches do not, reopened is work again. Checked with `python qc/run_qc.py --only report_fix`.
- docs/CHANGELOG.md, docs/changelog/entries/2026-12-24-report-closed-1224.md: the record.

## Plan review
- Round 1, gemini: CHANGES
  - Missed file [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/completion.py#L519-L558): in `_follow_merge`, closing a draft PR while CI runs or fails makes `pr` `None`, so `if pr and d.waits_for_person(branch)` is False and it falls through to `_start_next(..., "REPAIR_PR")`, handing the closed job back to an AI (when closed, stop tracking without `record_success` or `note(..., "worked")`).
  - Missed callers in [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/completion.py#L480-L503) and [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/completion.py#L850-L906): `_check_ended`, `waiting`/`after` jobs in `check()`, and `_start_next()` never check `d.waits_for_person(branch)`, so a job still in `auto_jobs` when its draft PR closes will be re-dispatched.
  - Wrong assumption in [lease_dispatch.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/lease_dispatch.py#L298-L310): `if self.waits_for_person(task.branch) and not task.live(now)` skips the guard during a live lease; if the owner hits a limit or low quota after the person closes the PR, `tick()` falls through to `_try_reassign` (which never checks `waits_for_person`) and reassigns the closed PR.
  - Missing tests in [check_report_fix.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/qc/checks/check_report_fix.py#L148-L156): it only checks `_note_closed_drafts` and `waits_for_person` on a stub, never `_follow_merge`, `_start_next`, `auto_dispatch`, or live-lease `tick` on a closed draft PR, which is why the gaps above passed.
- Round 2, gemini: CHANGES
  - Wrong assumption in [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/completion.py#L651-L729) and [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/completion.py#L801-L816): `_start_next` does not cover every post-run path—when a running worker exits after its PR closes, `_check_ended` still runs `failover.record_outcome` (penalizing the provider) and can take `fold()` (committing/pushing WIP and re-queuing), `_give_up()` (rewriting the task file), or `_again`'s `backoff` (`waiting=True` + `_requeue_task`), bypassing `_start_next`.
  - Same gap in [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/completion.py#L549-L567) (`_follow_merge`) and [completion.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/completion.py#L482-L485) (`_take_when_free`): before reaching `_start_next`, `_follow_merge` restores a deleted task file onto disk—or returns `[]` on `MISSING_TASK` and leaves the closed job stuck in `auto_jobs` forever—and `_take_when_free`/`_check_running` call `save_wip()` and push WIP commits to the closed PR's branch.
  - Missed callers in [watcher.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/watcher.py#L134-L137) and [lease_dispatch.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/tools/limitwatch/lease_dispatch.py#L811-L830): `_start_next` drops a closed job from `auto_jobs` without releasing its lease, so `has_active_work` (`waits_for_person and not task.live`) keeps AI Watch awake and `running_jobs`/`has_capacity` keep reserving an agent slot until the dead lease expires.
  - Simpler way: check `d.closed_by_person(branch)` once in `CompletionTracker.check()` for every non-running job (`after`, `awaiting_merge`, `waiting`, and exited workers after `_record_round_usage`) to drop `auto_jobs` and `reassigned` before `_follow_merge`/`_check_ended`/`_take_when_free`, and skip `closed_by_person(task.branch)` in `has_active_work`, `has_capacity`, and `running_jobs`.
  - Missing tests in [check_report_fix.py](file:///E:/final_proj/MICE/mice_system/.staging/report-send-test/qc/checks/check_report_fix.py#L148-L169): only `_start_next`, `tick`, and `_try_reassign` are tested on stubs—add cases covering `_follow_merge` (including missing task file), `_check_ended`, `auto_dispatch`, and `has_active_work` on a closed draft PR.

Plan decision: claude - took the reviewer's simpler way (one check in CompletionTracker.check, plus watcher); the dead lease may hold one agent slot until it expires, which is accepted.

## Review answer (round 1)
- All three gaps were real and are fixed: the start point in completion.py, reassign, and the live-lease tick. Tests added for each.
- Not changed: a worker already running when the PR is closed finishes its current run; it cannot open a new start afterwards.
