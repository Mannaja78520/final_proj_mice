# Record separate Claude-through-AGY quota observations

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Late: missed 2027-01-01 13:20: origin/main merged #798 into calibration.py; reconciling conflicts, re-verifying checks and changed QC (~25m) (was left: Finish changed QC (33 checks under PC RAM/CPU polite pacing), verify check_ai_watch load flake, push, open draft PR) / missed 2027-01-02 05:55: PR #818 linux (1) failed in check_ai_completion.py:302 (.astimezone() without BKK); fix + rule_check + changed QC (~15m) + GitHub CI (~10m) (was left: AI Watch independent review on draft PR #818, GitHub quick-qc + full-qc squash-merge, post-deploy live check)
ETA: 2027-01-02 07:45
Left: Fix check_ai_completion UTC TZ failure on PR #818, run rule_check trial, changed QC, push for green CI and AI Watch independent review
ETA-why: PR #818 linux (1) failed in check_ai_completion.py:302 (.astimezone() without BKK); fix + rule_check + changed QC (~15m) + GitHub CI (~10m)
Queue-reason: wake
Priority: urgent
Queue: auto
Tier: architect
Kind: project
Conversation: auto-20270102070928
Lease-until: 2027-01-02 08:03 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 07:32 +0700
After: gemini-quota-calibration
Branch: claude/agy-quota-observations
Last commit: 385fbad0
Plan: A53-5

## Goal
Keep durable local quota observations for the Claude and GPT models pool served by AGY and correct the demonstrated native Claude counter discontinuity. Also preserve native Claude reset timestamps from current CLI output. These changes share the calibration contract: pair observations only inside a known pool and reset window with a continuous counter.

## Objections
Checked `tools/limitwatch/calibration.py`, `tools/limitwatch/quota.py`, `config/ai_calibration.default.json`, and PR #798 (`claude-dedupe-v1`): keeping `claude-dedupe-v1` without bumping `CLAUDE_BASIS` would leave live `calibration.json` Claude fits paired across 85/86 `resets_at: null` snapshots, and reusing `_record_snapshot()` for `claude_agy` would drop fresh equal readings; resolved by bumping to `CLAUDE_BASIS = "claude-dedupe-guard-v1"` and adding `_record_observation()`.

## Requirements and decisions
- User chat, 2026-12-31: verify Claude, Codex and Gemini while the live observation opportunity exists. The calibration incident remains top priority. Start this follow-up only after verified delivery of gemini-quota-calibration.
- Use existing authorized quota reads. Record provider and pool, source observation timestamp, window, reset and remaining quota. Preserve history, avoid stale duplicates, keep telemetry local, and do not fabricate tokens or reuse Gemini calibration for Claude through AGY.
- Codex is a verification control. Do not change its production forecast absent a proven defect. For native Claude bring over only the proven discontinuity guard from the merged calibration if still missing. Keep sampling a separate concern from introducing a new scheduler estimate.
- User dispatch 2026-12-31: hard tier. Keep implementation PR a draft with auto-merge for independent AI Watch review. The live deployment requirement still applies even when the queue accepts Git merge evidence.

## Plan
1. Keep durable local observation-only history for AGY's `Claude and GPT models` pool (`claude_agy`) without training a fit or fabricating tokens:
   - `config/ai_calibration.default.json`: add `"claude_agy": {"kind": "quota_observation"}` under `"sources"` (no `"defaults"` fit).
   - `tools/limitwatch/quota.py`: add optional `pool=""` to `AgentQuota` and populate `pool=target_group` inside `_read_agy()` so the observation carries the exact pool selected by the reader rather than re-reading config later.
   - `tools/limitwatch/calibration.py`: handle `kind == "quota_observation"` in `collect()` via a dedicated `_record_observation()` (not reusing `_record_snapshot()` unchanged), using `quota.pool` (falling back to config only if empty) and `provider` (`cli` from config / fallback). Append observation-only rows (`ts`, `ai`, `provider`, `pool`, `source`, `observed_at`, `observation_only: true`, `buckets` with `left_percent`, `used_percent`, `resets_at`, no `tokens` key) to `quota_history.jsonl`. Deduplicate by `(pool, observed_at)` in `state["observations"][agent_id]`: skip repeated/stale cached reads (`observed_at <= prev_observed_at` for the same pool, or identical buckets only when `observed_at` is absent), while preserving fresh readings with equal quota values so pre-round freshness brackets stay intact. Keep `tokens`, `snapshots`, `fits`, `fits_by_kind` and `tokens_per_percent("claude_agy") == {}` untouched; render `observing` line in `format_line()`.
2. Fix native Claude `/usage` reset timestamp parsing in `tools/limitwatch/quota.py`:
   - Update `CLAUDE_LINE` to accept both modern intervening elapsed text (`1h 3m of 5h`, `day 2 of 7`) and legacy `/usage` lines, optional explicit year (`Jan 5, 2027`), optional timezone in parentheses `(Asia/Bangkok)` / `(UTC)` / `(+09:00)`, and absent reset without crossing line boundaries.
   - Update `_claude_reset(day, clock, now, year=None, tz_name=None)` to reuse `ResetClock.zone()` from `tools/limitwatch/reset_time.py` (backed by `config/ai_watch.json` `timezones`, `ZoneInfo`, and numeric offsets) before falling back to local TZ; handle explicit year, Dec->Jan and Jan->Dec year boundaries, and leap day Feb 29; return `None` for absent/invalid reset.
3. Guard native Claude snapshot calibration in `tools/limitwatch/calibration.py`:
   - Tag `claude_transcript` file-cache entries with `CLAUDE_BASIS = "claude-dedupe-guard-v1"` (preserving PR #798 message-id deduplication, `claude*` model filtering, and cumulative eviction sum) so evicting an older file when a newer larger file arrives never subtracts old usage or undercounts a rising total.
   - Apply the adjacent token-counter drop guard (`tok < previous_tokens -> prev.clear()`) in `_fit_snapshots()` to all snapshot-fitted agents (including `claude`, not only `gemini`), covering drops below `min_delta_percent` and ticks missing a window.
   - Scope unknown-reset refusal (`if agent_id == "claude" and not resets: prev.pop(win, None); continue`) and empty-refit clearing (`if aid == "claude" and not by_kind: ...`) strictly to `claude` so `None == None` never pairs Claude snapshots across unverified boundaries while existing Gemini forecasts remain unaffected.
   - In `load_state()`, when `claude_basis != CLAUDE_BASIS`, drop legacy pre-guard `claude` `fits`/`fits_by_kind`/`snapshots`/`tokens` before dispatch can read them while preserving Gemini/Codex state and append-only `quota_history.jsonl`. Preserve Claude promo semantics (`config/ai_promos.json`) and leave Codex untouched.
4. Verify with tests, fixed-corpus replay, live-sample comparison, mutation proof, and QC:
   - `qc/checks/check_ai_calibration.py`: add mixed-pool single-call AGY observation tests covering reader-carried `pool`, cached repeat (`observed_at <= prev_observed_at` -> skipped), fresh equal reading (`observed_at > prev_observed_at`, unchanged buckets -> recorded), no `tokens` key, no AGY fit, no paid inference calls, and unchanged Claude/Codex/Gemini state; add native Claude `/usage` parsing tests (modern/legacy/elapsed/explicit year/year boundaries/timezone/absent reset/model bucket) plus an `AgentPinger` low-quota test asserting the exact parsed retry deadline; add native Claude counter-drop (including below `min_delta_percent` and absent window), rising-total file eviction test, unknown-reset (`resets_at: None`), startup with legacy unguarded Claude fit + zero valid pairs (asserting Gemini's forecast survives migration), and promo tests.
   - Replay fixed frozen local corpus (`calibration.json` 200 live Claude snaps, `quota_history.jsonl` 2,257 Claude rows, and `.local/ai_watch/gemini-quota-pool-observations.jsonl` 99 live AGY rows) in isolated temp state and record raw before/after measurements in `docs/experiments/experiment-records.md`.
   - Prove regression checks fail when each fix is mutated, restore, update `docs/changelog/entries/2027-01-01-agy-quota-observations.md` + `docs/CHANGELOG.md` and `docs/PLAN.html` + `docs/plan_state.js`, run `python qc/run_qc.py --changed --quiet`, push, and open draft PR with label `auto-merge` for AI Watch independent review.
5. Post-deployment verification after merge (once main checkout updates and live AI Watch ticks): confirm `quota_history.jsonl` records a fresh `claude_agy` observation-only row (`pool: "Claude and GPT models"`, `observed_at`, `left_percent`/`used_percent`/`resets_at`, no `tokens`), `calibration.json` records `claude_basis: "claude-dedupe-guard-v1"` with no `claude_agy` fit, and new native Claude snapshots carry parsed non-null `resets_at`.

## Doing now
Draft PR #818 (`https://github.com/Mannaja78520/final_proj_mice/pull/818`, label `auto-merge`) updated with `385fbad0d` (`check_ai_completion.py:302` UTC TZ fix, `origin/main` merge, `rule_check` trial CLEAN 0/0, changed QC 1539/0); verifying GitHub `quick-qc` + `full-qc` green while keeping draft for AI Watch independent review -> squash-merge -> post-deploy live watcher check.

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
- 2027-01-01 12:21 +0700: verified live `claude -p /usage` (zero model cost) emits `Current session: 33% used · 51m of 5h · resets Jan 1, 4:30pm (Asia/Bangkok)` and `Current week (all models): 44% used · day 3 of 7 · resets Jan 5, 8pm (Asia/Bangkok)`. Updated `QuotaReader` parses both to `2027-01-01T16:30:00+07:00` and `2027-01-05T20:00:00+07:00`. Live `agy usage` emits `Gemini Models` (2 buckets) and `Claude and GPT models` (2 buckets).
- 2027-01-01 12:30 +0700: frozen-corpus replay (SHA-256 `298607771b78`, `974e913de921`, `8b04ae72468a`) recorded in `docs/experiments/experiment-records.md`: 99 AGY pool observations -> 0 before vs 89 observation-only `claude_agy` rows after (`provider="agy"`, `pool="Claude and GPT models"`, no `tokens`, `tokens_per_percent("claude_agy") == {}`, 10 cached repeats skipped, `gemini` 68 rows unchanged); 200 live Claude snaps (20 drops, 2 non-null resets) -> 0 verified pairs after (legacy unguarded fit cleared); 2,257 full Claude history rows (375 drops, 418 non-null resets) -> `5h` normal 2,394,255 (n=30), `week` normal 11,275,612 (n=8), `5h` promo 1,662,142 (n=1), `week` promo 3,369,726 (n=1).
- 2027-01-01 12:32 +0700: standalone `check_ai_calibration` 90/0 (15.6s), `check_quota_share` 100/0 (3.2s), reversible 8-case isolated mutation proof 8/8 caught and restored 90/0 (2m41s).
- 2027-01-02 05:06 +0700 gemini (`send-20270102045905`): merged `origin/main` (`d0680207`, including PR #798 `claude-dedupe-v1`); verified live `mice_system/.local/ai_watch/calibration.json` under `claude-dedupe-v1` still had 85/86 `resets_at: null` Claude snapshots (`5h 2.84M n=30`, `week 9.23M n=19`). Combined #798 deduplication + `claude*` model filter with our verified-reset guard under `CLAUDE_BASIS = "claude-dedupe-guard-v1"`, tested migration from `"claude-dedupe-v1"`, passed targeted QC 246/0 (78.5s: `check_ai_calibration` 98/0, `check_quota_share` 100/0, `check_changelog` 16/0, `check_rule_gates` 32/0) and `tools/sabotage.py` 4/4 caught & restored (2m42s).
- 2027-01-02 05:23 +0700 gemini (`send-20270102045905`): rebuilt `docs/systems/job-scheduler.md` and `docs/systems/motion-smooth.md` (`systems.py build`), proved `check_full_test` failure in managed scratch was caused solely by `TMPDIR` inside worktree (`52/0` green with standard `TEMP`), and passed `python qc/run_qc.py --changed --quiet` 1539/0 (285.4s) + `check_escalate` 77/0 (43.9s) on clean committed tree.
- 2027-01-02 07:33 +0700 gemini (`auto-20270102070928`): PR #818 `linux (1)` failed in `qc/checks/check_ai_completion.py:302` because `.astimezone()` formatted `(Asia/Bangkok)` resets in host UTC (`12-11 08:40`/`12-15 13:00`) once `_claude_reset()` honored `(Asia/Bangkok)`; fixed to `.astimezone(BKK)` (UTC/BKK repro `12-11 08:40` vs `12-11 15:40`), merged `origin/main` (`22341888`), rebuilt `docs/CHANGELOG.md`, ran `rule_check.py` trial (`flash_lite` subagent: CLEAN, 0/0, 4/10), passed `python qc/run_qc.py --changed --quiet` 1539/0 in 424.4s (`check_ai_completion` 95/0).
- Skills used: mice-debugging, mice-contract-check, mice-verification, token-thrift.

## Blocked
None (live `gemini-pool-v1` prerequisite verified 2027-01-01).

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 22341888

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_calibration.default.json` | Add `claude_agy` `quota_observation` source | modified | changed QC 1539/0 + 4/4 sabotage | afc57291 |
| `docs/CHANGELOG.md` | Generated changelog entry | modified | changed QC 1539/0 (`check_changelog` 16/0) | afc57291 |
| `docs/PLAN.html` | Mark A53-5 at qc with current session | modified | changed QC 1539/0 | afc57291 |
| `docs/changelog/entries/2027-01-01-agy-quota-observations.md` | Describe AGY observation & Claude guard changes | added | changed QC 1539/0 (`check_changelog` 16/0) | afc57291 |
| `docs/experiments/experiment-records.md` | Record frozen-corpus replay & live /usage proof | modified | isolated replay on SHA-256 frozen inputs | afc57291 |
| `docs/experiments/rule_check_trial.md` | Record before-delivery rule checker trial row (`flash_lite`: CLEAN, 0/0) | modified | `rule_check.py` 4/10 + changed QC 1539/0 | 385fbad0 |
| `docs/plan_state.js` | Publish updated A53-5 state | modified | changed QC 1539/0 | afc57291 |
| `docs/systems/job-scheduler.md` | Rebuild header via `systems.py build` (`check_ai_calibration`) | modified | changed QC 1539/0 (`check_systems` clean) | uncommitted |
| `docs/systems/motion-smooth.md` | Rebuild header via `systems.py build` (`check_ai_calibration`) | modified | changed QC 1539/0 (`check_systems` clean) | uncommitted |
| `qc/checks/check_ai_calibration.py` | Add AGY pool, /usage, pinger, eviction, guard & #798 migration tests | modified | changed QC 1539/0 (`check_ai_calibration` 98/0) + 4/4 sabotage | afc57291 |
| `qc/checks/check_ai_completion.py` | Format `(Asia/Bangkok)` reset in `BKK` so UTC Linux CI matches | modified | UTC/BKK repro + changed QC 1539/0 (`check_ai_completion` 95/0) | 385fbad0 |
| `tools/limitwatch/calibration.py` | Add observation-only AGY history, `claude-dedupe-guard-v1` & guards | modified | changed QC 1539/0 + 4/4 sabotage + `check_escalate` 77/0 | afc57291 |
| `tools/limitwatch/quota.py` | Carry AGY pool on AgentQuota, parse modern/legacy Claude /usage via ResetClock.zone | modified | changed QC 1539/0 + live /usage + 4/4 sabotage | afc57291 |

## Next
1. Leave draft PR #818 (`auto-merge`) as a draft so AI Watch runs independent review, marks it ready, and follows GitHub `quick-qc` + `full-qc` to squash-merge.
2. Post-deployment verification after merge and live main pull: confirm `quota_history.jsonl` records a fresh `claude_agy` observation-only row (`pool: "Claude and GPT models"`, `observed_at`, `left_percent`/`used_percent`/`resets_at`, no `tokens`), `calibration.json` records `claude_basis: "claude-dedupe-guard-v1"` with no `claude_agy` fit, and new native Claude snapshots carry parsed non-null `resets_at`.

## Tried
- Tried 2027-01-01 00:01:48 codex (hard): Checked A53-5 plan and handoff without a changelog at 2d9c6232 - failed: Changed QC 258 passed, 1 failed in 101.0s. check_changelog counts docs/plan_state.js as code. Add an entry describing only the deployment prerequisite.
- Stronger 2027-01-01 12:18:06 gemini (architect): gemini works on it now, model gemini-4-neon-high, effort high

## Plan review
- Round 1, codex: CHANGES
  - Reviewed the pushed task branch. The local worktree and ignored telemetry were unavailable.
  - A stricter Claude fit can yield zero valid pairs and leave the old fit in use. `collect()` only replaces saved fits when the result is nonempty, and dispatch runs before collection. Test startup with a legacy fit and zero valid pairs. [Calibration](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/calibration.py#L498-L531) · [Watcher](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/watcher.py#L210-L221)
  - Reusing `_record_snapshot()` unchanged would drop fresh AGY readings with identical quota values when tokens are absent. Test both a cached repeat and a fresh equal reading, and deduplicate by pool and observation timestamp. [Snapshot writer](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/calibration.py#L356-L380)
  - The plan ends at merge. Add a post-deployment watcher check that confirms an AGY history row was written and no AGY fit was created. [Task plan](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/handoff/tasks/agy-quota-observations.md)
- Round 2, codex: CHANGES
  - Reviewed the pushed task branch. The local worktree and ignored telemetry were unavailable.
  - Claude sums only the newest 50 transcripts. Replacing an older file with a larger one can raise the total while undercounting new tokens, so the drop guard still accepts a broken interval. Add a rising-total eviction test and reject that pairing. [Counter](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/calibration.py#L335-L354)
  - The quota reader uses the watcher’s startup registry. Rereading the config when writing history can label a cached AGY result with a different pool after a config update. Carry the pool selected by the reader into the observation. [Watcher](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/watcher.py#L74-L80) · [Reader](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/quota.py#L357-L380)
  - The generic unknown-reset and empty-refit rules can also remove an existing Gemini forecast. Scope those changes to Claude and assert that Gemini’s forecast survives the migration. [Fitting and persistence](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/calibration.py#L512-L529)
  - Reuse `ResetClock.zone()` for offset and timezone lookup. Add a low-quota test that asserts the exact retry deadline, since the pinger uses the parsed timestamp to block dispatch. [Timezone lookup](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/reset_time.py#L34-L46) · [Pinger](https://github.com/Mannaja78520/final_proj_mice/blob/claude/agy-quota-observations/tools/limitwatch/pinger.py#L324-L346)
Plan decision: gemini - adopt all four Round 2 Codex findings: cumulative CLAUDE_BASIS cache for rising-total eviction, reader-carried AgentQuota.pool, Claude-scoped unknown-reset and empty-refit preserving Gemini forecast, and ResetClock.zone reuse with AgentPinger low-quota retry deadline test.
