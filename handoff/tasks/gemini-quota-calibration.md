# Match Gemini quota calibration to its token pool

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Late: missed 2026-12-31 19:46: check_plan_first passed (380/380 in 147s); changed QC measured 181s on this branch; review and CI merge ETA unknown (was left: Pool regression, migration, replay, changed QC and draft PR) / missed 2027-01-01 00:25: The previous ETA expired before the conflict repair. The calibration is live after PR #767. PR #777 needs two plan files reconciled and changed QC. AI Watch review and exact-head CI timing remain unknown. (was left: Close A53-4 and task record on main via draft PR review and CI)
ETA: 2027-01-01 06:40
Left: Reconcile PR #777 and finish local changed QC
ETA-why: The previous ETA expired before the conflict repair. The calibration is live after PR #767. PR #777 needs two plan files reconciled and changed QC. AI Watch review and exact-head CI timing remain unknown.
Queue-reason: repair_pr
Priority: urgent
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270101062434
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 06:34 +0700
Branch: claude/gemini-quota-calibration
Last commit: add20b38
Plan: A53-4

## Goal
Fix demonstrated Gemini quota calibration input mismatches and compare dispatch decisions on a fixed historical replay.

## Requirements and decisions
- User chat, 2026-12-31: compare Gemini quota forecasts against observed quota by round, fix proven conversion errors, and show same-input dispatch before and after.
- Hard because the fit controls admission across two windows; preserve the quota floor, reset and held-quota semantics. Pooled snapshots cannot prove an unrun Main task's actual use. No live quota spending is needed for historical replay.

- 2026-12-31 managed user request: hard, draft with auto-merge, AI Watch owns independent review and readiness. No changes to PR #744 or admission policy. Plan A53-4 (refiled from unheaded A60-31 under `# A53` AI Watch). No open user decisions.
- Scope check: shared pool and falling counters affect both windows. Keep fixtures, fit and evidence together. Avoid new workers or model-specific policy. Test fixed inputs once per baseline/candidate, stop on mismatch, preserve unknowns.
- Skills: mice-debugging, mice-contract-check, mice-verification, token-thrift, grilling, codebase-design, plain-speak, caveman.

## Plan
1. Reconcile baseline and live lease; ask an independent advisor to challenge calibration/pool mapping and migration design. Keep overlapping PR #744's quota receipt changes separate.
2. Prove on fixtures that Claude-through-AGY token records contaminate the Gemini numerator when shared transcript paths are summed, and that a falling rolling transcript total invalidates a fit interval. Confirm the provider grouping before filtering, preserve raw token units, and handle legacy cached fits/state without mixing bases. Do not tune the quantile or lower the quota floor to manufacture a dispatch change.
3. Use the smallest production fix in the calibrator, test against pre-fix behavior, and replay quota snapshots and token rows with unchanged historical thresholds. For model-specific fits require enough credible same-model measurements before changing scheduling policy. Report ambiguous intervals, resets, overlap and rates separately from clean pairs. Persist sanitized measured results in the experiment records.
4. Build one changelog entry, run changed QC and the mutation check, then follow independent review and GitHub QC to merge. Verify delivery.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 42fe4fab

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Generated changelog (`prs: 767`) | modified | changed QC 262/0 in 118.6s on add20b38 | 9930032d |
| `docs/PLAN.html` | Mark A53-4 done under AI Watch area A53 | modified | changed QC 262/0 in 118.6s on add20b38 | 9a8caf21 |
| `docs/changelog/entries/2026-12-31-gemini-quota-calibration.md` | Link PR #767 in changelog entry | modified | changed QC 262/0 in 118.6s on add20b38 | 9930032d |
| `docs/plan_state.js` | Published A53-4 done state | modified | changed QC 262/0 in 118.6s on add20b38 | 9a8caf21 |
| `promt.md` | Pre-existing local prompt log, excluded from PR | modified | not run | uncommitted |

## Facts found
- calibration.py:288-328 sums a recency-capped set of shared AGY transcript files, with no model filter. quota.py and config/ai_agents.json read separate Gemini Models and Claude and GPT models pools. A sample of 360 recent files included 3,016,028 raw Claude tokens. That sample does not prove contamination of the Dec 29 incident itself.
- From 144 historical WAIT_QUOTA events, 94 had a preceding quota sample within 6 minutes. Replaying the existing fit with 200 snapshots reproduced 152.2%/38.0% at Dec 29 17:31:45 +0700. Splitting when the transcript counter drops gave 159.4%/42.5%; dispatch eligibility stayed 0/94 with either variant. This was an in-memory diagnostic, not production code.
- Dec 24 03:06 +0700 quota-share round: Neon High, 30.09M raw, observed account delta 31.54 points in 5h and 7.85 weekly, one adjacent overlapping logged worker. Dec 28 11:02 +0700 FaceReg round: Carbon High, 13.28M raw, same-window 52.49 points in 5h and no logged worker overlap, versus 67.2 points using incident conversion. Dec 24 02:30 +0700 worked-memory interval: recorded round 3.40M raw, account usage rose 4.26 points while transcript aggregate fell 15.58M. Dec 29 face duplicate run has first sample after start, so 43.16 points within the bracket is partial only.
- Use qc/checks/check_ai_calibration.py; do not expose user transcript content or run paid workers merely to create measurements.

- Follow-up user order at 19:01 +0700: use the naturally overlapping workers for concurrent live observations, and add only missing instrumentation needed to distinguish pool, observation time, and overlapping rounds. Keep telemetry local and avoid attributing shared deltas to individuals when overlap is unresolved. Fixed replay inputs are in the main checkout's ignored .local/ai_watch/gemini-quota-replay/. Temporary live sampler writes .local/ai_watch/gemini-quota-pool-observations.jsonl (separate pool readings from one AGY response, 30 s cadence, no paid worker launches). Compare historical before/after on the fixed set and keep the separate concurrent live evidence. Follow through merge.

- 19:18 +0700 codex send-20261231191048. CONTINUE, clean initial 32e28953, origin/main 08b3d186 + one task commit. Rules check green, providers ON. Gemini advisor (ai_advisor.py, configured hard, 163.8s, actual model/usage unreported) warned about per-row identity, cache migration, evictions and two QC fixtures. Verified config/ai_agents.json:347,421,530 and quota.py:253. In 360 recent files every nonzero usage row identified model (2,398 Gemini, 57 Claude). token_budget.py:split sums raw AGY fields. No content copied.
- 19:23 isolated candidate fixture all matched after importing os into standalone harness. check_ai_calibration + check_quota_share exit 0 (136/136, 68.9s), three unrelated escape SyntaxWarnings. No paid test workers. Local sampler + token_usage.jsonl elapsed_seconds provide overlap, pool id is ai, source time now stored separately from scan time. QC writes transient generated files and plan RUNNING line, excluded from code checkpoint.
- 19:27 mutation exit 0, 2/2 caught (mixed models and falling counter), restored green in 167.6s wall. WIP 6889bb7d. Changelog area needs lowercase slug.
19:20 isolated baseline fixture: mixed 185 vs 35, legacy cache 999999 vs 820000, stale fit 250000, eviction 70 vs 105, falling-counter 158 vs 150/200. First harness needed Path normalization. Real-time Claude promo affects fixture, compare against unchanged pre-migration value. WIP push 4cbc395b after guard requested WIP title. Implement fixes. Use existing pool ID and round timestamps with quota observation time. Preserve unrelated state and append-only history.
- 19:30 94/94 baseline Gemini pairs reproduced after parsing Gemini separately from Codex. Admission 0/94 both ways. Four comparisons per window, MAE 5.176 to 6.001 (5h), 7.517 to 3.786 (week). Confirmed mixed pool on live files and concurrent workers separately. See docs/experiments/experiment-records.md, 2026-12-31 Gemini calibration. Changelog check green with ai-watch. Auto-recorded 19:26 red below is deliberate sabotage, restored and green 19:27.
- 20:01 +0700 gemini auto-20261231195043: reconciled missed 19:46 ETA challenge. Followed items 1-3 and 5 (kept verified 6889bb7d calibration/replay/mutation, restored 8 transient web build assets, set 20:15 ETA); skipped item 4's extra `plan_gate.py review --by claude_agy` because `61640e75` already recorded `## Plan review` Round 1 gemini APPROVE (`check_plan_first`, `check_handoff_first`, `check_escalate`, `check_changelog`, `check_systems` 380/380 green in 147.4s) and `claude_agy` is quota-limited until 23:44 +0700. PRs #744 and #764 do not overlap touched files.
- 20:05 +0700 gemini auto-20261231195043: `python qc/run_qc.py --changed --quiet --again` passed 1074/1074 in 177.6s; transient web build and plan RUNNING dirt restored. Opening draft PR with label `auto-merge` for AI Watch independent review and GitHub CI.
- 20:13 +0700 gemini auto-20261231195043: Draft PR #767 opened; GitHub `quick-qc`, `windows`, and `linux (1,2,3,5,6,7,8)` passed, while `linux (4)` failed `check_plan_areas` (`got ['A60'], want []`) because `A60-31` in `docs/PLAN.html` had no `# A60` heading. Refiled under existing AI Watch area `# A53` as `A53-4`, regenerated `docs/plan_state.js`, and verified `check_plan_*` green locally.
- 21:30 +0700 claude auto-20261231212250: PR #767 had CONFLICTS with main after #768, #769, #770 and #758, so GitHub started no CI on `6e34c7e3`. Merged origin/main `cd0a0c71` as `d20dcedf`. Only generated files conflicted (`docs/CHANGELOG.md`, the RUNNING line in `docs/PLAN.html`, `docs/plan_state.js`); rebuilt with the tools, calibration code unchanged. Changed QC on `d20dcedf` 1074/0 in 195.2s; QC's generated web and plan files restored. `promt.md` is the local prompt log and stays uncommitted.
- 21:37 +0700 claude auto-20261231212250: GitHub on `67adb4e1`: `quick-qc`, `windows` and 7 of 8 Linux shards passed (`linux (4)` too); `linux (3)` failed 1198/1 in `check_local_program` (run 52982193121: `config/partners.json` line 1 `Expecting propert...`). Not from this branch, which does not touch that file or check. Cause: `qc/checks/check_partners.py:140` writes `{ not json` into the real `config/partners.json` for a moment; it and `check_local_program` are both in shard 3, not `SOLO`, and take 0.7 s and 0.6 s, so they share the pool. Switched on and off: with `MICE_PARTNERS` at a broken file the same assertion fails with the same error (18/3), without it 21/0. The overlap inside that CI run is inferred from the shard split and times, the log has no per-check clock. Follow-up for its own PR, not done here: let `check_partners` edit a temp copy through `MICE_PARTNERS`, as `check_ways_in` does. Until then a red `check_local_program` with this error is the race: rerun the failed job.
- 23:40 +0700 claude auto-20261231233057: the head conflicted with main again after #744, #772 and #774, so GitHub ran no checks on `01156aa5`. Merged origin/main `5dfd1079` as `3f9305ed`; the only conflict was `docs/experiments/experiment-records.md` (two sections appended at the same place), both kept whole. Changed QC on `3f9305ed` 1161/0 in 275.4s, with #744's quota reader in the tree.
- Independent review at 21:50 +0700 on `d3f27dd2`: APPROVE by a fresh claude chat (own vendor, no other was free), PR marked ready at 21:52. The review mark (sha1 of changed lines, as `review_gate.py` computes it) is the same before and after the merge, `e1605175`, so the approval covers the new head.
- Reviewer's non-blocking finding, accepted: the upgrade drops the old mixed-pool Gemini fits, so until the first clean fit forms `round_need` returns `{}` and no Gemini round is held for its size. Only the 3% floor and the `quota_parallel` bands hold then. The 0/94 replay does not cover this one-time gap. After deploy, watch the first Gemini dispatches; no code change, because an unknown need not blocking is the existing policy.
- 23:46 +0700 claude auto-20261231233057: PR #767 squash-merged as `fef0b2f9` at 23:44 +0700, head `80294886`, all 11 GitHub checks green (`linux (3)` too, so the partners.json race did not return). The three code files on origin/main equal the branch. Not live yet: AI Watch (pid 11404) runs the main checkout, which is at `a6498ed5`, 2 commits behind, and its `calibration.json` has no `gemini_basis`. A pull there is blocked by local `docs/PLAN.html`, `docs/plan_state.js` and an untracked copy of this task file, which are other sessions' state, so it was left alone. After the next pull and AI Watch restart, expect `gemini_basis: gemini-pool-v1`, then watch the first Gemini dispatches.
- 2027-01-01 00:08 +0700 gemini auto-20261231235621: verified zero diff vs `origin/main` (`fef0b2f9`) across `tools/limitwatch/calibration.py`, `qc/checks/check_ai_calibration.py`, `qc/checks/check_quota_share.py`, and `docs/experiments/experiment-records.md`. Reconciled the `CLASH` (`multiple live leases`) left because `fef0b2f9` and stalled follow-up PR #776 (`claude/gemini-quota-record`, red `quick-qc` missing `Not run:`) kept `Owner: claude` and `Status: doing`. Read-only check of `E:/final_proj/MICE/mice_system`: `docs/PLAN.html`/`docs/plan_state.js` diff there is only QC's `# RUNNING:` line from 23:50 and untracked `handoff/tasks/gemini-quota-calibration.md` is the 19:03 pre-worktree draft (untouched per worktree safety rule); `tools/ai_watch.py:218` auto-reloads on disk code changes once `mice_system` pulls `origin/main`. Closing `A53-4` and releasing task as `done` on `claude/gemini-quota-calibration`.
- 2027-01-01 00:45 +0700 claude_agy auto-20270101003939: check said CONTINUE on `e9058b8e`. Record-close draft PR #777 (label auto-merge) on `e9058b8e`: `quick-qc` and `windows` green, Linux shards running. No code change in this round; only this task record. Main checkout `E:/final_proj/MICE/mice_system` left untouched (outside this worktree, other sessions' state); its pull stays a user/main-session step. Released as done so #777 lands with the final record.
- 2027-01-01 06:28 +0700 codex auto-20270101062434: board and lease check `CONTINUE` at `06283b61`. #767 merge `fef0b2f9` and all 11 GitHub checks verified. #777 was ready, conflicting, and had no current-head checks. Converted it back to a draft with `auto-merge` retained per the current user instruction. Local rule generation check green. Main runtime was already on `89dacfd7` with AI Watch ON and `gemini_basis: gemini-pool-v1`. The old 23:50 plan marker and untracked calibration draft are superseded; the current local plan marker is 01:42, calibration task is tracked and clean, and a separate routing-task draft would collide with a pull of #784. Leave that other task's local work in place. The only PR conflicts are the shared plan source and generated state.

## Doing now
No implementation pending. Calibration design and acceptance were reviewed under #767. The remaining #777 work is independent review, exact-head GitHub QC, and merge through AI Watch.

## Done
- 2027-01-01 06:33 +0700: merged fetched `42fe4fab` locally as `add20b38`. Kept #784's routing row; applied only the existing A53-4 closure to the current plan, republished plan state, and regenerated the changelog. The five-file PR diff against `42fe4fab` is record-only and passes `git diff --check`. An index check against the old first parent flagged inherited whitespace in two main files; those files are outside the PR diff.
- Changed QC `python qc/run_qc.py --changed --quiet --again`: 262/0 in 118.6s (local `qc/last_run.log`). Reverted only known QC-generated output from this worktree. No new production tests or local full QC in this record-only round; prior production replay, mutation and full GitHub QC evidence is retained.
- `tools/limitwatch/calibration.py`: count only Gemini-model rows (registry `discover.prefix`) from shared AGY transcripts, keep evicted files' last totals once, drop legacy mixed-pool Gemini fits/snapshots via `gemini_basis`, skip stale cached AGY readings by `observed_at`, reset fit intervals when the counter falls. Checked by `qc/checks/check_ai_calibration.py` (fixtures + 2/2 mutation), fixed 94-pair replay, and changed QC (1074/0 in 177.6s).
- `qc/checks/check_ai_calibration.py`: regression fixtures for mixed models, legacy cache, eviction, falling counter. Checked by changed QC (1074/0 in 177.6s).
- `qc/checks/check_quota_share.py`: fixture calibration files carry `gemini_basis` so round-fit tests keep their fits. Checked by changed QC (1074/0 in 177.6s).
## Next
AI Watch follows draft PR #777 through independent review, readiness, exact-head quick/full QC and squash merge. On merge verify A53-4 is done and PR #767 is linked in the changelog on `origin/main`. Production already reports `gemini_basis: gemini-pool-v1`.

## Tried
- Tried 2026-12-31 19:26:42 codex (hard): a code change - failed: still red: check_ai_calibration
- Stronger 2026-12-31 19:37:08 claude_agy (architect): claude_agy works on it now, model claude-opus-5-5-medium, effort medium

## Plan review
- Round 1, gemini: APPROVE
  - Checked [gemini-quota-calibration.md](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/handoff/tasks/gemini-quota-calibration.md) against [calibration.py](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/tools/limitwatch/calibration.py), [quota.py](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/tools/limitwatch/quota.py), [ai_agents.json](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/config/ai_agents.json), callers ([watcher.py](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/tools/limitwatch/watcher.py), [lease_dispatch.py](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/tools/limitwatch/lease_dispatch.py), [handoff_live.py](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/tools/handoff_live.py)), and tests ([check_ai_calibration.py](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/qc/checks/check_ai_calibration.py), [check_quota_share.py](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/qc/checks/check_quota_share.py)).
  - Gemini row filtering matches `agents.gemini.discover.prefix` (`gemini-`), keeps raw token units aligned with [token_budget.py](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/tools/limitwatch/token_budget.py) and [jobs.py](file:///E:/final_proj/MICE/wt_claude-gemini-quota-calibration/tools/limitwatch/jobs.py), and fails closed if the registry prefix is missing.
  - State migration (`gemini_basis`) clears only legacy Gemini fits/snapshots without touching Codex/Claude or append-only `quota_history.jsonl`, skips stale cached AGY readings via `observed_at`, keeps evicted file totals once, and clears pending and absent windows on counter drops.
  - No >80%-confident defect, missed caller, data-loss risk, or missing regression check found; admission policy and PR #744 stay untouched.
