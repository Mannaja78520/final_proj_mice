# Dispatch waits forever: a hard round is estimated above a full 5h window

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Late: missed 2026-12-27 20:23: Changed QC passed in 389.7 seconds. Fetched branch matched and the lease was verified. (was left: Changed QC and push to draft PR 757)
Queue-reason: wake
Priority: urgent
ETA: unknown
Left: AI Watch independent re-review, GitHub checks and merge
ETA-why: The tracked writer must exit before AI Watch starts independent review. CI passed on 6e1f80cc and reviewer/merge queue timing varies.
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20261227223222
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-27 23:49 +0700
Branch: claude/quota-estimate-1227
Last commit: 6e1f80cc
Plan: -

## Goal
AI Watch must not wait forever: PR 744 sat about 15 h because a usual hard round was estimated at 73-128% of a whole Codex 5h window.

## Requirements and decisions
- 2026-12-27, user (project thread): asked whether work splitting and Claude hooks are working well. 2026-12-27, project coordinator (not the user): hand both fixes found by that check to Codex.
- Acceptance: cause proven from real rows (not guessed); an estimate above a full window can no longer block dispatch silently; regression check fails without the fix; changelog entry; local --changed QC green.
- Base on origin/main. Do NOT wait for PR 744 (it is the task this bug blocks) and do not edit its branch or worktree.
- 2026-12-27, current user dispatch: leave this PR draft with `auto-merge`; AI Watch owns independent review and readiness. Keep provider controls, limits, leases and explicit pauses intact.
- 2026-12-27, independent PR review: a task that waits after an advisory must name the quota windows that actually block it. Acceptance: one task-specific report across repeated waits, no report if a fallback starts, and the original forecast advisory and near-full allowance still work.
- 2026-12-27, second independent PR review: apply the same wait reporting to review selection. A reviewer must pass role, availability and slot checks before its forecast can explain a wait. Preserve ranking and draft protection.

## Doing now
- Reproduce the missing review diagnostic through the tracked draft in `qc/checks/check_review_gate.py`. Use `tools/limitwatch/review_gate.py` to collect the shared admission blockers and report only after selection finds no reviewer. Share formatting and task-level deduplication with `tools/limitwatch/completion.py` and `tools/limitwatch/lease_dispatch.py`. Update the existing changelog entry.
- Review repair (hard, under the existing architect task): reproduce a near-full admission followed by a tracked wait, identify the blocking bucket using the same rule as admission, and report only when candidate selection ends in a wait. Verify fallback admission and repeated waits. Own `tools/limitwatch/share.py`, `tools/limitwatch/lease_dispatch.py`, `tools/limitwatch/completion.py` and `qc/checks/check_quota_share.py` for this repair.
- `tools/limitwatch/token_budget.py`: require three distinct tasks and use an upper median round per task. Verify the original and repaired quota estimates in `qc/checks/check_quota_share.py`.
- `tools/limitwatch/lease_dispatch.py`: report over-capacity estimates once at the shared estimate source used by new arrivals, continuations, reassignments and review. Check the forecast plus quota floor against 100%. Preserve capacity and the near-full exception. Verify ordinary waits, sparse-history admission after reset, and forecast diagnostics across passes in `qc/checks/check_quota_share.py`.
- `qc/checks/check_auto_dispatch.py`: isolate the per-PC heavy Codex lock from fake jobs and leases so the existing dispatch regression can run from a managed worker. Real lock coverage stays in `qc/checks/check_ai_dispatch.py`.
- `docs/changelog/entries/2026-12-27-quota-estimate.md` and `docs/CHANGELOG.md`: record the fix and regenerate the changelog. Run changed QC before pushing the draft.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 7e003e8d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuild changelog with review wait detail | modified | `changelog.py build`, changed QC green (1,935 assertions) | 12efa7e0 |
| `docs/changelog/entries/2026-12-27-quota-estimate.md` | Include independent review waits in task-specific reporting | added | `changelog.py build`, changed QC green (1,935 assertions) | 12efa7e0 |
| `qc/checks/check_auto_dispatch.py` | Isolate fixture from the machine slot | modified | Changed QC recovered all seven baseline failures | 53033c30 |
| `qc/checks/check_quota_share.py` | Reproduce sparse forecast history and the tracked quota wait after an advisory | modified | Original code fails both log assertions, caught 2 of 2 mutations, changed QC green | e536070f |
| `qc/checks/check_review_gate.py` | Cover quota wait after availability/role/slot waits, repeated wait, shared caller and fallback | modified | Targeted QC 179/179 green; 3/3 sabotage mutations caught; changed QC green (1,935 assertions) | 6e1f80cc |
| `tools/limitwatch/completion.py` | Keep the tracked writer wait using shared reporting | modified | Changed QC green (1,935 assertions) and 2/2 mutations caught | 12efa7e0 |
| `tools/limitwatch/lease_dispatch.py` | Share task wait report format and deduplication | modified | Changed QC green (1,935 assertions); sabotage dedup mutation caught | 12efa7e0 |
| `tools/limitwatch/review_gate.py` | Report blocking windows only when no eligible reviewer fits; keep `_reviewer` `str or None` contract | modified | Changed QC green (1,935 assertions); 3/3 mutations caught; Claude Opus advisor APPROVE | 6e1f80cc |
| `tools/limitwatch/share.py` | Share the window decision between admission and diagnostics | modified | Changed QC green (1,935 assertions) | e536070f |
| `tools/limitwatch/token_budget.py` | Make the quota estimate draw from distinct tasks | modified | Focused QC, 2/2 mutations caught, changed QC green | 5f63b217 |

## Facts found
- Commit `12efa7e0` changed `ReviewGate._reviewer` (`tools/limitwatch/review_gate.py:164`) to return `(agent, quota_blocks)`, crashing `LateChallenge._begin` (`tools/limitwatch/late_challenge.py:176`) in CI shard `linux (6)` (run `52130895659`, `AttributeError: 'tuple' object has no attribute 'split'`). Passing optional `quota_blocks=None` preserves `str | None` for all callers.
- AI Watch log 2026-12-27 17:34-18:20: WAIT_QUOTA quota-early-reset needs codex 73.7-128.2% of 5h.
- Unproven guess: cached input tokens are counted at full weight (.local/ai_watch/token_usage.jsonl, calibration.json). Prove or reject it first.
- 18:28 +0700, replay from the main worktree's ignored AI Watch files: three reported Codex hard rounds are 1,104,524, 7,259,481 and 19,566,987 raw tokens. `round_tokens` picks the largest as p75. Its 2,707-second row has no recorded exit code and contains 164,835 new, 19,356,018 cached and 46,134 output tokens. The input file stopped changing at 03:04, before the 17:34–18:25 estimate jumps.
- Saved fit at 18:25:13 +0700: 152,654 raw tokens/1% (5h, 94 samples) and 215,355/1% (week, 14 samples). Replayed 128.179% and 90.859%. The live 18:20:55 event logged 128.2% in 5h, then 18:25:13 logged 129.8%; exact earlier fits were overwritten. Both numerator and calibration count cache reads as raw tokens. Variation during this interval comes from the calibration fit, with cache-heavy sparse round history setting the numerator.
- `share.fits` already permits an oversized round in a window with at least 90% left. A 5h reset still cannot clear a near-whole-week estimate with under 90% left in that independent bucket. Need assess the permissible and useful fallback before changing dispatch.
- All three reported Codex rows are from `quota-early-reset` itself. Matching rollout percentages from first to last observation increased by 4/0, 32/5, and 13/2 points (5h/week), respectively. The largest round consumed roughly 32/5 points versus the pooled estimate of 128.2/90.9. The available rollout snapshots nearest 18:25 show 33%/89% remaining for Codex. Gemini observed 93.46%/13.32%. Using the logged estimates, both fail before and after replacing only the 5h bucket with 100%. Gemini's three hard rows cover two tasks. There were also `task is waiting: person` skips from 17:44 to 18:03, so the full age of PR 744 cannot be attributed to quota.
- 18:32 +0700 Gemini advisor (`gemini-4-neon-high`, high, read-only, `.local/ai_watch/quota-estimate-1227-advisor.txt`) confirmed unit parity and the cross-window failure. Rejected proportional reduction of both buckets because no enforced quota bound or validated proportional usage model would support it. The newly confirmed one-task evidence supports withholding the estimate under the existing insufficient-history policy. Keep real quota floors and existing near-full behavior. Report genuinely oversized estimates separately so operators can reassess or split.
- Skills used: `mice-debugging`, `mice-contract-check`, `mice-verification`, `token-thrift`, `caveman`, `plain-speak`. Reviewed the hard-work design questions against the existing task requirements and QC pack.

## Done
- Pushed `6e1f80cc` to draft PR #757 (`auto-merge`, mergeable). GitHub `quick-qc` (run `52139682400`, 29 s) and `full-qc` (run `52139682378`, all 8 Linux shards including `linux (6)` plus `windows`) passed. Releasing the writer lease so AI Watch runs independent review on exit.
- Changed QC (`python qc/run_qc.py --changed --quiet --jobs 2`) passed 1,935 assertions, zero failures, in 1,171.9 s (an earlier default-concurrency run had 1,933 passes and 2 IDLE-priority CPU-starvation failures in `check_job_scheduler`, which passed 27/27 in 16.0 s isolated and inside `--changed --jobs 2`).
- Restored `ReviewGate._reviewer` `str or None` return contract via optional `quota_blocks=None` and verified availability, role, slot, fallback and dedup behavior (`check_review_gate`, `check_late_challenge`, `check_quota_share`: 179 passed, 0 failed in 138.4 s; `sabotage.py` caught 3/3 mutations; Claude advisor `claude-opus-5-6` returned `VERDICT: APPROVE` in 52 s; Codex missed-ETA challenge items 1-5 satisfied).
- Second review reproduced on `24a44fd0`: 33 passed and the two new diagnostic assertions failed in 95.2 s. No quota wait appeared when providers were disabled or a fallback started, and the real tracked draft stayed waiting with the weekly forecast blocker. GitHub full QC on `24a44fd0` passed (run `52116844007`) before this repair.
- Review reproduction on `872c40a8` with the new fixture: 92 passed and five failed (5.4 s QC time). The two new log assertions reproduced the finding, while three existing capacity assertions failed because the fixture left a fake Gemini process running. Move the fallback launch after those assertions and simulate the Codex worker exit before resuming its task.
- Corrected fixture on `872c40a8`: 95 passed, only the two targeted log assertions failed (5.9 s). The real tracked launch succeeds at 100%/100% and emits the advisory. At 100%/89% the real tracked retry waits twice without a quota diagnostic. The fallback still launches. QC's repeated-red reminder fired even though both runs intentionally used the unfixed implementation. Consult Gemini on the smallest admission/diagnostic boundary before the production edit.
- Gemini confirmed the shared blocker predicate and the need to report independently of the existing `waiting` flag. The first mutation command exited before running QC because `wait_for.py` did not forward the piped spec. Use the explicit spec-file input.
- Mutation QC with an explicit spec file caught 2 of 2 mutations and finished green after restore (101 s wall time). It catches both lost diagnostics after a prior availability wait and duplicate diagnostics on successive waits. The successful near-full launch still emits its forecast advisory, the actual block names only the weekly bucket, and the fitting fallback launches without a task wait event.
- Review repair changed QC passed 1,330 assertions, zero failures, in 389.7 s. The runner printed a stderr warning and two notices that no worked-memory record was written. The eight pre-existing web paths showed no content diff and were excluded from staging. Local full QC, hardware and watcher restart were not run. Fetched `origin/main` advanced to `cc67bb6d` (PR #756) and GitHub still reported #757 mergeable before the push.
- Pushed review repair `e536070f` to PR #757. GitHub confirmed the head, draft state, `auto-merge` label, mergeability and started CI. AI Watch was ON and had the live Codex review-fix worker in `auto_jobs`. This checkpoint updates handoff only and releases the writer without marking the task done.
- Source lookup and real-row replay. Rules generation check passed. Plan registered in the system STATE block.
- Regression against original production code (51.9 s): 85 passed and the four new assertions failed as expected. Repeated rounds selected 19,566,987 instead of 7,259,481, the sparse history returned 128.179%/90.859% instead of no estimate, the usable post-reset window stayed blocked, and the oversized wait had no distinct diagnostic.
- Focused quota regression passed. The sabotage runner independently reverted task sampling and oversized-wait reporting, caught 2 of 2 mutations, restored production files, and passed again (about 65 s wall time).
- First changed QC ran 273.8 s and reported 1,020 passes and 17 failures across auto dispatch, changelog, CLI isolation, owner proof and token-budget checks. The changelog entry was untracked. The managed worker sets `TEMP`, `TMP` and `TMPDIR` inside the worktree, and the fake CLI tried to read the active task lease. Stage the entry and use the standard OS temp folder for fixture isolation on the next run. Compare anything still failing with the baseline.
- With the changelog staged and temporary folders outside Git, changed QC ran 268.3 s with 1,084 passes and eight failures. CLI isolation, owner proof, token budget and changelog recovered. Seven auto-dispatch assertions and the plan check remained. The plan check requires full code paths in Doing now, now restored above. Compare the dispatch assertions on fetched main.
- Fetched main `bd34f704` reproduced the same seven auto-dispatch failures (34 passed, 57.9 s) in an isolated worktree. Live `heavy_busy` returned true for Codex hard and false for simple. The dispatch fixture fakes processes and leases but had still been reading this managed worker's real per-PC lock. Stub only that external slot in the fixture. `check_ai_dispatch` exercises real locking with its own lock directory and tests the busy result at the dispatcher boundary.
- With the slot isolated, changed QC ran 258.9 s with 1,090 passes and two failures. Auto dispatch recovered. The plan gate now recognizes the file coverage and requires a recorded independent plan review. The worked-memory assertion observed a change in the real shared store. Check evidence for concurrent writers before rerunning.
- The shared worked-memory store changed at 18:56:14 +0700 during QC, with a success recorded for the concurrently tracked `stop-hook-parent-1227` task. Neither test nor production files on this branch write that record. Rerun with the normal lock and external fixture temp folder.
- Recorded both Gemini plan reviews and the final decision. Scoped plan gate passed on `e8406204`. The updated focused check caught 2 of 2 mutations in about 66 s and finished green after restore. It tests a supported oversized forecast on a tracked follow-up, reports it once across passes, and keeps the near-full allowance. It also reports a forecast of 98% when the 3% floor takes it over 100%.
- Final changed QC with temporary fixtures outside Git passed: 1,095 assertions, zero failures, 281.1 s. Existing invalid-escape warnings in unrelated browser checks did not fail the run. Full QC runs in GitHub.
- `origin/main` advanced to `7e003e8d` (PR 755, Stop-hook fix). Rebuilt the only conflicting file, `docs/CHANGELOG.md`, from both entries and recorded the merge as `2e17db98`. `git diff --check` and the plan gate passed on the integrated tree. Rerun changed QC there before push.
- Integrated changed QC passed: 1,095 assertions, zero failures, 275.8 s. The live AI Watch record still tracks this Codex hard worker for `claude/quota-estimate-1227`. Its ended-worker path hands the draft to independent review and continues through GitHub checks and merge.
- Opened PR #757 as a draft with `auto-merge`. GitHub quick QC on `eeb1153d` reported 614 passes and one failure in 18.6 s (`check_escalate`): two later Claude attempts had no committed stronger takeover. The current managed Codex repair recorded its takeover at 19:31:37 +0700. The Gemini advisor independently confirmed the original acceptance and the required escalation record; the read-only advisor command completed in 85.9 s. This advice precedes the separate AI Watch PR review.
- GitHub full QC on `eeb1153d` failed for the same reason. Shard Linux (8) reported 3,060 passes and one failure in 148.8 s. After the escalation record, local changed QC passed 1,095 assertions with zero failures in 361.1 s, including `check_escalate`. The run printed existing browser-check escape warnings. Local full QC, hardware, and a daemon restart were not run.
- On escalation checkpoint `9dd6a2ea`, GitHub quick QC passed in 39 s (run `52110195418`). Full QC run `52110195413` passed the escalation shard, but Linux (6) failed three Hub pairing browser assertions after 1,619 passes in 160.2 s. Only the handoff file changed between the two run heads. Rerun the failed shard on the same head to distinguish an intermittent failure from a repeatable blocker.
- Full QC run `52110195413`, attempt 2, passed on the same `9dd6a2ea` head. Linux (6) passed in 2m02s and all shards plus the aggregate passed. The three Hub pairing failures did not reproduce. GitHub also reported Node.js 20 action deprecation notices.
- Released the writer lease for AI Watch. Local `check_escalate` and `check_handoff_first` passed 254 assertions in 61.6 s on the release checkpoint.

## Next
1. On writer exit, AI Watch tracks the final checkpoint, verifies GitHub checks, and owns independent review, readiness and merge for draft PR #757 with `auto-merge`. Keep the task open until GitHub proves delivery.

## Blocked
- Independent re-review needs the tracked writer to exit. GitHub Quick and Full QC passed on `6e1f80cc` and verify this release checkpoint before merge.

## Tried
- Tried 2026-12-27 18:29:25 codex (hard): Read required elapsed_seconds in the replay of every historical usage row - failed: Older unreported rows have no elapsed_seconds; optional field extraction recovered the replay
- Stronger 2026-12-27 18:32:32 gemini (hard): gemini answered as advisor, model gemini-4-neon-high
- Tried 2026-12-27 18:39:33 claude (hard): a code change - failed: still red: check_quota_share
- Tried 2026-12-27 19:11:45 claude (architect): a code change - failed: still red: check_quota_share
- Stronger 2026-12-27 19:31:37 codex (architect): codex works on it now, model gpt-6.2-sol, effort high
- Tried 2026-12-27 20:06:49 codex (architect): a code change - failed: still red: check_quota_share
- Tried 2026-12-27 20:07:43 codex (architect): Replay the tracked wait in the existing shared quota fixture - failed: The first fixture also left a fake Gemini process loaded during three existing capacity checks. The isolated replay corrected those and reproduced only the two expected missing-diagnostic failures.
- Stronger 2026-12-27 20:10:33 gemini (hard): gemini answered as advisor, model gemini-4-neon-high
- Tried 2026-12-27 20:13:42 codex (architect): a code change - failed: still red: check_quota_share
- Stronger 2026-12-27 22:52:44 gemini (architect): gemini works on it now, model gemini-4-carbon-high, effort high
- Tried 2026-12-27 23:02:16 gemini (architect): a code change - failed: still red: check_review_gate
- Tried 2026-12-27 23:04:29 gemini (architect): a code change - failed: still red: check_review_gate
- Stronger 2026-12-27 23:09:28 claude (architect): claude answered as advisor, model claude-opus-5-6

## Plan review
- Round 1, gemini: CHANGES
  - Root cause remains (`tools/limitwatch/token_budget.py:78-92`, `tools/limitwatch/calibration.py:214-235`): requiring 3 distinct tasks only delays recurrence. Your replay showed 19.6M raw (98.9% cached) tokens used 32%/5% (5h/week), yet `_collect_codex` fits per-file raw `total_tokens` against account-wide integer-step `used_percent` (152k/215k tok/1%, 4x-18x low); after 3 hard tasks finish, `round_need` will again exceed 100%/90% and `share.fits` (`tools/limitwatch/share.py:80`) will block forever whenever `week < 90%`, even after a 5h reset to 100%.
  - Missed callers (`tools/limitwatch/completion.py:884,918-923`, `tools/limitwatch/lease_dispatch.py:424,463,534`, `tools/limitwatch/review_gate.py:165`): `WAIT_QUOTA_OVERSIZED` only runs in `auto_dispatch` (`lease_dispatch.py:1026`), which skips tracked `auto_jobs` (line 994); waiting follow-up/PR-repair jobs (`completion._start_next`), `_try_reassign`, `_try_return`, `fresh_resume_board`, and `review_gate._reviewer` all call `has_capacity(..., check_round=True)` and still block silently.
  - Threshold gap and infinite wait (`tools/limitwatch/lease_dispatch.py:1026`, `tools/limitwatch/share.py:67-82`): checking `p > 100` misses estimates in `[100 - floor, 100]` (97%-100%) and cross-window blocks like `week: 90.9%` at 89% left (logged as ordinary `WAIT_QUOTA`), and `continue` still leaves dispatch blocked forever instead of fixing the miscalibrated estimate or ignoring implausible `> 100%` / uncalibrated estimates.
  - Unlisted edit (`handoff/tasks/quota-estimate-1227.md:32,38-45`): `qc/checks/check_auto_dispatch.py` is modified and named in `## Doing now` but missing from `## File status`, breaking per-file handoff and `save_wip` file ownership.
  - Missing tests (`qc/checks/check_quota_share.py:456-489`): no test covers 3 distinct hard tasks under the replayed 152k/215k calibration fit at `5h=100%, week=89%`, nor `completion._start_next` / `has_capacity` under an oversized estimate.

Response to round 1: report oversized and floor-impossible forecasts at the shared admission boundary, and add a three-task replay for a tracked continuation. The original failure stops at the estimator because one task supplied every sample. Account-wide calibration bias remains plausible, but first-to-last percentages from a few runs cannot calibrate the shared fit or justify overriding a well-supported independent weekly forecast. The task acceptance is to remove this unsupported block and surface any supported block that exceeds a window. The shared gate preserves the existing near-full exception and capacity limits. Recalibration would require separately identified usage changes over a representative range of accounts and workloads.
- Round 2, gemini: CHANGES
  - Round 1 scope answer on leaving `calibration.py` refit out of this task is reasonable, and `qc/checks/check_auto_dispatch.py` is now tracked in `## File status`.
  - Side-effect bug in `tools/limitwatch/lease_dispatch.py:815-821`: logging `WAIT_QUOTA_OVERSIZED` inside `has_capacity` emits false-positive waits whenever a later candidate IS free in `_try_reassign` (`:532`), `fresh_resume_board` (`:636`), `tools/limitwatch/review_gate.py:165`, and `tools/limitwatch/completion.py:780,914-915`.
  - Duplicate spam in `tools/limitwatch/completion.py:914,921,521`: when no AI fits, `_start_next` calls `_free(agent)` twice in one tick and repeats every tick while `waiting=True`, unlike `WAIT` (`if not job.get("waiting")`). Keep `has_capacity` pure and emit `_round_wait` only at real wait points when no candidate is free.
  - Bucket mismatch in `tools/limitwatch/lease_dispatch.py:849-858`: `_round_wait` tests `want + min_left_percent > 100` on every live bucket instead of only buckets that actually failed `share.fits` (`left < FRESH_LEFT and left - want < floor`, `tools/limitwatch/share.py:79-81`); a passing `5h=100%` (`128.2%`) misclassifies an ordinary wait on another bucket (even in `qc/checks/check_quota_share.py:505-520`, where `5h=100%` passes and `week=89%` blocks on `90.9%`, `90.9+3<=100`).
  - Multi-agent mismatch in `tools/limitwatch/lease_dispatch.py:849,1031`: `any(...)` across all `free` agents reports `WAIT_QUOTA_OVERSIZED` even when another free agent only needs an ordinary reset; require every blocking agent to be oversized (or distinguish per-agent oversized vs ordinary wait).
  - Missing tests in `qc/checks/check_quota_share.py:511-521`: exercise `completion._start_next` (not only `_free`) to verify no `WAIT_QUOTA_OVERSIZED` when a fallback AI is free, no duplicate per-tick logs while waiting, and no false `WAIT_QUOTA_OVERSIZED` when only a non-oversized bucket blocked.

Plan decision: Codex - Move the advisory to `round_need` and use `QUOTA_ESTIMATE_OVERSIZED`, a per-agent and tier forecast warning, not a task wait or a claim about which bucket blocked it. Emit once until the set of oversized windows changes. Actual queue waits still list each candidate's amounts. Shared capacity still uses the same current quota, floors and near-full rule. Add checks for the floor boundary, the warning on a follow-up, successful admission at near-full quota, and suppression across passes. Keep calibration physics and waiting other than this incident separate, as agreed in round 2.

## Review findings
By codex, 2026-12-27 20:29 +0700. Fix each one, or write here why it is wrong.

tools/limitwatch/review_gate.py:184, A tracked PR blocked by an oversized reviewer forecast still logs only `NO_INDEPENDENT_REVIEW`. Collect the blocking windows from otherwise eligible reviewers and report them once per task when no reviewer can start.

VERDICT: CHANGES
