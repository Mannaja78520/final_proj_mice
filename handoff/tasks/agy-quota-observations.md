# Record separate Claude-through-AGY quota observations

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
ETA: 2027-01-01 12:48
Left: Plan review, quota/calibration fixes, replay, mutation proof, changed QC, draft PR
ETA-why: Merged main and verified live gemini-pool-v1; implementation covers 3 small code/config files plus tests (~30m)
Queue-reason: explicit queue
Priority: urgent
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270101120657
Lease-until: 2027-01-01 13:03 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 12:18 +0700
After: gemini-quota-calibration
Branch: claude/agy-quota-observations
Last commit: 7424a172
Plan: A53-5

## Goal
Keep durable local quota observations for the Claude and GPT models pool served by AGY and correct the demonstrated native Claude counter discontinuity. Also preserve native Claude reset timestamps from current CLI output. These changes share the calibration contract: pair observations only inside a known pool and reset window with a continuous counter.

## Requirements and decisions
- User chat, 2026-12-31: verify Claude, Codex and Gemini while the live observation opportunity exists. The calibration incident remains top priority. Start this follow-up only after verified delivery of gemini-quota-calibration.
- Use existing authorized quota reads. Record provider and pool, source observation timestamp, window, reset and remaining quota. Preserve history, avoid stale duplicates, keep telemetry local, and do not fabricate tokens or reuse Gemini calibration for Claude through AGY.
- Codex is a verification control. Do not change its production forecast absent a proven defect. For native Claude bring over only the proven discontinuity guard from the merged calibration if still missing. Keep sampling a separate concern from introducing a new scheduler estimate.
- User dispatch 2026-12-31: hard tier. Keep implementation PR a draft with auto-merge for independent AI Watch review. The live deployment requirement still applies even when the queue accepts Git merge evidence.

## Plan
1. Keep durable local observation-only history for AGY's `Claude and GPT models` pool (`claude_agy`) without training a fit or fabricating tokens:
   - `config/ai_calibration.default.json`: add `"claude_agy": {"kind": "quota_observation"}` under `"sources"` (no `"defaults"` fit).
   - `tools/limitwatch/calibration.py`: handle `kind == "quota_observation"` in `collect()` via a dedicated `_record_observation()` (not reusing `_record_snapshot()` unchanged), reading `provider` (`cli`) and `pool` (`usage.group`) from `config/ai_agents.json` with config fallback. Append observation-only rows (`ts`, `ai`, `provider`, `pool`, `source`, `observed_at`, `observation_only: true`, `buckets` with `left_percent`, `used_percent`, `resets_at`, no `tokens` key) to `quota_history.jsonl`. Deduplicate by pool and source observation timestamp in `state["observations"][agent_id]`: skip repeated/stale cached reads (`observed_at <= prev_observed_at` for the same pool, or identical buckets only when `observed_at` is absent), while preserving fresh readings with equal quota values so pre-round freshness brackets stay intact. Keep `tokens`, `snapshots`, `fits`, `fits_by_kind` and `tokens_per_percent("claude_agy") == {}` untouched; render `observing` line in `format_line()`.
2. Fix native Claude `/usage` reset timestamp parsing in `tools/limitwatch/quota.py`:
   - Update `CLAUDE_LINE` to accept both modern intervening elapsed text (`1h 3m of 5h`, `day 2 of 7`) and legacy `/usage` lines, optional explicit year (`Jan 5, 2027`), optional timezone in parentheses `(Asia/Bangkok)` / `(UTC)` / `(+09:00)`, and absent reset without crossing line boundaries.
   - Update `_claude_reset(day, clock, now, tz_name=None)` to resolve explicit numeric offsets, `UTC`/`GMT`, `ZoneInfo`, and `config/ai_watch.json` `timezones` before falling back to local TZ; handle explicit year, Dec->Jan and Jan->Dec year boundaries, and leap day Feb 29; return `None` for absent/invalid reset.
3. Guard native Claude snapshot calibration in `tools/limitwatch/calibration.py`:
   - Apply the adjacent token-counter drop guard (`tok < previous_tokens -> prev.clear()`) in `_fit_snapshots()` to all snapshot-fitted agents (including `claude`, not only `gemini`), covering drops below `min_delta_percent` and ticks missing a window.
   - Refuse to pair observations across an unverified reset boundary (`if not resets: prev.pop(win, None); continue`) so `None == None` never pairs snapshots across resets.
   - Add `CLAUDE_BASIS = "claude-guard-v1"` in `load_state()` to drop legacy unguarded `claude` `fits`/`fits_by_kind` before dispatch can read them (while preserving `snapshots`, `tokens`, and Codex/Gemini state); in `collect()`, clear `fits`/`fits_by_kind` for snapshot sources when a refit yields empty `by_kind`. Preserve Claude promo semantics (`config/ai_promos.json`) and leave Codex untouched.
4. Verify with tests, fixed-corpus replay, live-sample comparison, mutation proof, and QC:
   - `qc/checks/check_ai_calibration.py`: add mixed-pool single-call AGY observation tests covering both a cached repeat (`observed_at <= prev_observed_at` -> skipped) and a fresh equal reading (`observed_at > prev_observed_at`, unchanged buckets -> recorded), verifying no `tokens` key, no AGY fit, no paid inference calls, and unchanged Claude/Codex state; add native Claude `/usage` parsing tests (modern/legacy/elapsed/explicit year/year boundaries/timezone/absent reset/model bucket); add native Claude counter-drop (including below `min_delta_percent` and absent window), unknown-reset (`resets_at: None`), startup with legacy unguarded fit + zero valid pairs (both before and after `collect()`), and promo tests.
   - Replay fixed frozen local corpus (`calibration.json` 200 live Claude snaps, `quota_history.jsonl` 2,257 Claude rows, and `.local/ai_watch/gemini-quota-pool-observations.jsonl` 99 live AGY rows) in isolated temp state and record raw before/after measurements in `docs/experiments/experiment-records.md`.
   - Prove regression checks fail when each fix is mutated, restore, update `docs/changelog/entries/2027-01-01-agy-quota-observations.md` + `docs/CHANGELOG.md` and `docs/PLAN.html` + `docs/plan_state.js`, run `python qc/run_qc.py --changed --quiet`, push, and open draft PR with label `auto-merge` for AI Watch independent review.
5. Post-deployment verification after merge (once main checkout updates and live AI Watch ticks): confirm `quota_history.jsonl` records a fresh `claude_agy` observation-only row (`pool: "Claude and GPT models"`, `observed_at`, `left_percent`/`used_percent`/`resets_at`, no `tokens`), `calibration.json` records `claude_basis: "claude-guard-v1"` with no `claude_agy` fit, and new native Claude snapshots carry parsed non-null `resets_at`.

## Doing now
Addressed Round 1 Codex plan review (legacy fit startup + empty refit test, fresh equal AGY observation dedup by pool + `observed_at`, post-deploy verification step). Pushing updated plan for Round 2 review (`tools/plan_gate.py review`) before editing `tools/limitwatch/quota.py`, `tools/limitwatch/calibration.py`, `config/ai_calibration.default.json`, and `qc/checks/check_ai_calibration.py`.

## Facts found
- Existing quota_history held 2,004 Claude CLI and 3,199 Gemini snapshots at inspection, zero Claude-through-AGY snapshots despite seven worker usage rows. The temporary direct AGY sampler captures both separate pools now.
- Claude CLI strict historical replay matched one weekly observation from 13 timed rounds (0.745 forecast vs 1.0 observed) and no 5h brackets. Candidate Gemini patch preserves the Claude CLI fit on all 200 in-memory snapshot points; Claude AGY still has no fit. Local replay metadata is in .local/ai_watch/gemini-quota-replay/.
- Codex scan of 200 recent rollouts found 4,936 numeric samples per window, all main pool and expected window length. Seven matched rounds had median absolute error 4.11 points (5h) and 4.32 points (week); this alone does not identify an implementation bug.

- Native Claude confirmed same-class continuity issue: 8 counter decreases in 200 snapshots, five with 5h quota use rising before reset. Dec 31 18:41–18:43 +0700 fell 2,208,376 tokens while 5h usage rose by 4 points. In-memory guard isolation changed 5h token rate from 1,943,602 to 1,861,340 per %-point and weekly from 10,619,547 to 18,963,606 on the identical live snapshot set. No causal on-queue result yet; replay on same inputs before dispatch changes. Expected code overlap with Gemini patch requires the merge dependency.

- Native Claude reset parsing is also reproduced against real current output (Dec 31 19:xx +0700): the CLI emits "Current session: 42% used · 1h 3m of 5h · resets Dec 31, 11:30pm (Asia/Bangkok)" and "Current week (all models): 13% used · day 2 of 7 · resets Jan 5, 2027, 8pm (Asia/Bangkok)". The unmodified QuotaReader returned ok with 58%/87% left but both reset_at values None. The existing regex expects a single delimiter immediately followed by resets and no explicit year. Add real-format fixtures, preserve legacy behavior, and compare parsing outcomes. Do not reconstruct historical reset times that were never recorded.

- 23:54-23:58 +0700, Codex auto-20261231235232. Lease CONTINUE, fetched branch d1962d87 matches origin and contains fef0b2f9. All 11 checks on #767 passed. #776 is a record-only PR. Shared main a6498ed5 lacks the marker in tools/limitwatch/calibration.py. AI Watch PID 11404 started 22:53 there, and its 23:53 calibration.json has no gemini_basis. No live delivery evidence.
- Three paths collide with a pull: modified docs/PLAN.html and docs/plan_state.js, untracked handoff/tasks/gemini-quota-calibration.md. The dependency got a separate Gemini lease at 23:56. No changes to those files in main, no restart. tools/limitwatch/lease_dispatch.py:938 checks Git delivery, which does not verify the running process. Repeated claims cannot clear this gate.
- Skills used for triage: mice-debugging, mice-contract-check, mice-verification and token-thrift. Generated AI rules match. Literal JS comparison missed the escaped dash. A53-5 matches decoded plan state exactly. Implementation, replay and mutation tests deferred until delivery.

- 2027-01-01 00:04 +0700: added the missing plan changelog. Changed QC on 3cf0daaf passed 259/259 in 49.7s (qc/last_run.log). Eight generated web files matched HEAD byte for byte. Excluded QC running stamps. The live 00:03:36 calibration.json still lacks gemini_basis and main is still a6498ed5. Automatic failure tracking raised the tier to architect. No implementation PR yet.
- 2027-01-01 12:15 +0700 gemini auto-20270101120657: merged origin/main (`d6f3aeea`, including #767 and #784) as `7424a172` (resolved `docs/PLAN.html`, `docs/plan_state.js`, `docs/CHANGELOG.md` keeping both sides). Confirmed live `mice_system/.local/ai_watch/calibration.json` has `gemini_basis: gemini-pool-v1`. Live inspection: 200 Claude snapshots have 19 counter drops and 198/200 `resets_at: null`; full `quota_history.jsonl` has 2,255 Claude rows (418 non-null resets, 1,837 all-null resets) and 3,469 Gemini rows, 0 `claude_agy` rows; `.local/ai_watch/gemini-quota-pool-observations.jsonl` has 99 rows (89 unique `observed_at`, 10 distinct `claude_agy` bucket transitions from 59.14% to 0.0% 5h left). Windows Python lacks `tzdata` (`ZoneInfoNotFoundError`), so timezone resolution must reuse `config/ai_watch.json` `timezones` alongside `ZoneInfo` and numeric offsets.
- Skills used: mice-debugging, mice-contract-check, mice-verification, token-thrift.

## Blocked
None (live `gemini-pool-v1` prerequisite verified 2027-01-01).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d6f3aeea

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Generated entry | modified | changelog.py check passed | 3cf0daaf |
| `docs/PLAN.html` | A53-5 dependency and next step | modified | A53-5 matches published state | 2d9c6232 |
| `docs/changelog/entries/2027-01-01-agy-quota-observations.md` | A53-5 prerequisite | added | changelog.py check passed | 3cf0daaf |
| `docs/plan_state.js` | Publish A53-5 | modified | A53-5 matches published state | 2d9c6232 |

## Next
- 2027-01-01 production prerequisite satisfied: watcher restarted on 42fe4fab, containing #767 and #784; live calibration.json records gemini-pool-v1. Begin native reset parsing, counter continuity, and observation-only AGY history. User says AGY Claude is a small backup pool; do not spend paid calls just to calibrate it.
1. Wait for the gemini-quota-calibration owner to reconcile the three main paths, update main safely, restart AI Watch and verify a new calibration.json with gemini_basis = gemini-pool-v1. Confirm the running checkout includes #767 and inspect the first Gemini dispatch. A merged PR or a new lease alone is insufficient.
2. After verification, resume A53-5 on this branch, confirm lease and review the plan before code. Check pool history producers, then run the fixtures, fixed replay, mutation proof and changed QC above. AI Watch handles draft review and readiness.

## Tried
- Tried 2027-01-01 00:01:48 codex (hard): Checked A53-5 plan and handoff without a changelog at 2d9c6232 - failed: Changed QC 258 passed, 1 failed in 101.0s. check_changelog counts docs/plan_state.js as code. Add an entry describing only the deployment prerequisite.
- Stronger 2027-01-01 12:18:06 gemini (architect): gemini works on it now, model gemini-4-neon-high, effort high

## Plan review
- Round 1, codex: CHANGES
  - Reviewed the pushed task branch. The local worktree and ignored telemetry were unavailable.
  - A stricter Claude fit can yield zero valid pairs and leave the old fit in use. `collect()` only replaces saved fits when the result is nonempty, and dispatch runs before collection. Test startup with a legacy fit and zero valid pairs. [Calibration](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/calibration.py#L498-L531) · [Watcher](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/watcher.py#L210-L221)
  - Reusing `_record_snapshot()` unchanged would drop fresh AGY readings with identical quota values when tokens are absent. Test both a cached repeat and a fresh equal reading, and deduplicate by pool and observation timestamp. [Snapshot writer](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/calibration.py#L356-L380)
  - The plan ends at merge. Add a post-deployment watcher check that confirms an AGY history row was written and no AGY fit was created. [Task plan](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/handoff/tasks/agy-quota-observations.md)
