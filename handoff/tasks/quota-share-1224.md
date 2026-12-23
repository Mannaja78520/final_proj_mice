# Share work by the quota that would be lost, and use the Claude pool inside agy

Owner:
Queue-reason: ready for owner diff review before PR
Queue: paused
Conversation: auto-202612232011
Lease-until:
Status: doing
Waiting-for: claude (diff review before PR)
Updated: 2026-12-24 03:32 +0700
Branch: claude/quota-share-1224
Last commit: 4778bd96
Plan:
Tier: hard
Kind: project

## Goal
Work goes to the AI whose quota would otherwise be thrown away at its reset, every AI on this PC gets a share, and a time-limited offer (Claude usage counts half until 4 January 2027) does not spoil the token estimates.

## Requirements and decisions
- 2026-12-23 22:21 (user, project thread): spread work over all AIs by default unless the user names one.
- 2026-12-23 23:28 (user): follow offers such as Claude's double usage and allocate work so the quota is used well.
- 2026-12-24 00:52 (user): finish everything; use the tokens before they reset.
- This branch starts from `claude/token-budget-1224` (token limit per task). Do not change that behaviour.

## Doing now
Files: `tools/limitwatch/share.py` (new), `tools/limitwatch/lease_dispatch.py`, `tools/limitwatch/calibration.py`, `tools/gemini_dispatch.py`, `config/ai_agents.json`, `config/ai_model_tiers.json`, `config/ai_promos.json` (new), `tools/limitwatch/agents.py`, `tools/limitwatch/quota.py`, `tools/ai_advisor.py`, `tools/handoff_live.py`, `qc/lib/qc.py`, `qc/checks/check_ai_failover.py`, `qc/checks/check_ai_watch_lease.py`, `qc/checks/check_auto_dispatch.py`, `qc/checks/check_ai_completion.py`, `qc/checks/check_ai_calibration.py`, the hard-coded agent names listed in step 2, `qc/checks/check_quota_share.py` (new), `docs/systems.json` plus the built `docs/systems/`, one change-log entry plus the built `docs/CHANGELOG.md`.

1. `tools/limitwatch/share.py`, pure functions, standard library, no file or network access.
   - `surplus(bucket, now)`: `left_percent` minus the percent of the window's time still to run. Positive = more quota than time, so some would be lost. None when `left_percent`, `reset_at` or the window length is unknown, or `reset_at` is in the past.
   - `rank(agent, quota, running, now)`: sort key, fewest running jobs first (this spreads the work), then the biggest surplus of the LONGEST window that is known, then the biggest `min_left_percent`. Unknown surplus sorts after every known one. Last tie-break is the caller's order (`prefer_order(tier)`), not the registry order.
   - `auto_dispatch` in `lease_dispatch.py` uses it instead of `capacity_rank`. The filters before it (switch off, limited, `min_left_percent`, tier fit) stay exactly as they are.
2. New agent `claude_agy` in `config/ai_agents.json`: vendor `claude`, cli `agy`, `usage.kind agy_usage`, `usage.group "Claude and GPT models"`, `max_parallel 1`, placed after gemini and before claude in `fallback_order` and `tier_prefer`; tiers in `config/ai_model_tiers.json`: simple and normal = a sonnet low or medium model, hard and architect = opus medium. Measured: one opus high job emptied the five-hour window in about 11 minutes, so this pool is small.
   - `AgentRegistry.resolve("agy")` must still give gemini and `resolve("claude")` still claude.
   - Reviews: `claude_agy` is the SAME vendor as claude, so it may never be the independent reviewer of Claude's work, and the other way round.
   - `tools/gemini_dispatch.py` gets `--agent` (default gemini) used for the on/off switch, the tier table and `enter()`.
   - Provider switches: turning `claude` off also stops `claude_agy`; `claude_agy` can be switched off alone.
   - Look at every hard-coded name and change only those that would be wrong: `tools/ai_advisor.py:57,94`, `tools/handoff_lease.py:69`, `tools/limitwatch/jobs.py:244,261,263`, `tools/limitwatch/lease_dispatch.py:825`, `tools/plan_gate.py:217`, `tools/skill_use.py:207`, `tools/web_look.py:340,404`.
3. `config/ai_promos.json`: list of `agent, from, until, factor, source, checked`. First entry: claude, factor 0.5 on both windows, 2026-12-22 02:00 +0700 to 2027-01-04 07:00 +0700.
   - `calibration.py` never fits samples from inside and outside an offer together; the estimate for now uses samples of the same kind, or the other kind converted by the factor when there are too few, and says which.
   - An expired or malformed entry is ignored with one log line, never a crash.
4. `qc/checks/check_quota_share.py`, each item with a case that fails when the code is wrong: quota that resets sooner wins at equal percent; unknown data never wins; an idle AI wins over a busy one; expired reset; the vendor rule both ways; `resolve` of agy and claude; the switch rules; samples across the start of an offer are not mixed; malformed offers file.
5. Run `check_quota_share`, `check_ai_watch`, `check_ai_failover`, `check_token_budget`, `check_run_usage` one by one, add the change-log entry, build the docs, commit after each step and push. Do not open the PR: the owner of this task reads the diff first.

6. All seven points under Plan review are part of this plan: build them too, and also run `check_ai_watch_lease` and `check_auto_dispatch`. Update an old check only where it counts agents or their order; never weaken what it proves.

Never: touch the main checkout, restart AI Watch, start real AI jobs from a test, or push to main.

## Plan review
- Round 1, gemini: CHANGES
  - `share.py` `rank()`: mapping unknown surplus to `0` contradicts step 4 ("unknown data never wins") because `surplus` can be negative (e.g. 20% left with 80% time left = `-60`), letting unknown (`0`) beat negative known surpluses; sort unknown after all known values (`(1, 0)` vs `(0, -surplus)`).
  - `share.py` `rank()`: breaking ties by registry order (`claude, codex, gemini` in [ai_agents.json](config/ai_agents.json)) overrides `tier_prefer`/owner order in [lease_dispatch.py](tools/limitwatch/lease_dispatch.py#L890-L907) and breaks [check_auto_dispatch.py](qc/checks/check_auto_dispatch.py#L155-L160) (`quota_reader=None`, expects `gemini`); tie-break by `free` (`prefer_order(tier)`) order instead.
  - Missed file [agents.py](tools/limitwatch/agents.py#L48-L79): `enabled()` only checks `control_dir / aid`, so disabling `claude` will not disable `claude_agy`, and `resolve("agy")` depends on dict order; add `tools/limitwatch/agents.py` to `## Doing now` (for `plan_gate.py`) and cascade vendor disable in `enabled()`.
  - Missed bug in [ai_advisor.py](tools/ai_advisor.py#L82-L90): `_advisor_model_effort()` calls `mod.resolve_model_effort(...)` without `agent=provider`, so `claude_agy` would fall back to `gemini` models; pass `agent=provider` and add `advisor_tier` for `claude_agy` in [ai_model_tiers.json](config/ai_model_tiers.json).
  - Broken existing QC checks omitted from files and step 5: adding `claude_agy` breaks [check_ai_failover.py](qc/checks/check_ai_failover.py#L182) (`prefer_order("hard")`), [check_ai_watch_lease.py](qc/checks/check_ai_watch_lease.py#L117-L125) (expects 3 agents and keys `by_cli` by `argv[0]`, clobbering `agy`), and [check_auto_dispatch.py](qc/checks/check_auto_dispatch.py#L99-L172) (`claude_agy` left unlimited); update them (and [qc.py](qc/lib/qc.py#L83-L94) `agents_any_work`) and run `check_ai_watch_lease` + `check_auto_dispatch` in step 5.
  - [quota.py](tools/limitwatch/quota.py#L224-L237): `_read_agy()` has no cache so `read_all()` runs `agy usage` twice per pass, and keeping `gemini.usage.extra_groups` duplicates the Claude/GPT pool on the board while removing it fails [check_ai_failover.py](qc/checks/check_ai_failover.py#L119-L120); cache `_read_agy()` per `argv` and reconcile `extra_groups` with that check.
  - [calibration.py](tools/limitwatch/calibration.py#L236-L285): [handoff_live.py](tools/handoff_live.py#L620-L626) calls `format_line()` from saved state without calling `collect()`; store promo/normal fits separately and resolve for `now` in `estimate()`/`format_line()` so offer boundaries switch immediately.

Plan decision: claude - all seven points of round 1 are right and are now in the plan (step 1 wording, file list, step 6); nothing is disputed, so no second round.
- Round 2, gemini: CHANGES
  - Step 3 (`tools/limitwatch/calibration.py:211-235`): ignoring expired entries in `config/ai_promos.json` breaks the goal once `2027-01-04 07:00 +0700` passes, because `_fit_snapshots()` refits stored historical snapshots on every `collect()` and would reclassify the Dec 22–Jan 4 promo snapshots as normal and mix them into post-promo fits; keep valid expired entries to tag historical timestamps and only ignore/log malformed ones.
  - Missed broken check (`qc/checks/check_ai_completion.py:77,258,345,473`): `World` loads the real `config/ai_agents.json`, so adding `claude_agy` leaves it unlimited in the `wait`, `backoff`, and `untried-limit` cases (it gets dispatched instead of waiting/backing off); update those fixtures and add `check_ai_completion` to step 5.
  - Missed broken check & state-shape contract (`qc/checks/check_ai_calibration.py:74,107-132,189-191`): it copies the real `config/ai_agents.json` and asserts `len(board_data["calibration"]) == 3` / `"== CALIBRATION (3)"`, plus `st["fits"][aid][win]["tokens_per_percent"]`; keep `state["fits"]` in that shape (store split normal/promo fits in a sibling key), update the count assertion, and run `check_ai_calibration` in step 5.
  - Vendor-rule gap in `tools/plan_gate.py:217` and `tools/web_look.py:340`: both compare reviewer vs author by string equality (`w == by`, `a != author`), so `claude` and `claude_agy` will treat each other as another vendor; compare by vendor (`handoff_lease.vendor` or `AgentRegistry.same_vendor`) in both.
  - Step 3 timestamp trap (`config/ai_promos.json`): `"2026-12-22 02:00 +0700"` fails Python `datetime.fromisoformat()` (space before `+0700`), which would silently drop the first promo as malformed; store ISO-8601 or parse both ISO and `handoff_lease.parse_stamp`, and test a valid active promo in `check_quota_share.py`.

Plan decision: gemini - adopt all five round-2 points (keep valid expired promos for historical tagging while inactive for now, preserve `state["fits"]` + sibling `fits_by_kind`, parse both ISO and stamp dates, vendor compare in plan_gate/web_look, update check_ai_completion/check_ai_calibration) alongside round-1 points.

## Done
- Step 1 (`74427398`): pure `surplus()`/`rank()` in `tools/limitwatch/share.py` (longest known window, unknown after negative known, tie-break by caller `prefer_order`); wired into `lease_dispatch.py`.
- Step 2 (`4dda06fa`, `9735199c`): added `claude_agy` in `config/ai_agents.json` & `ai_model_tiers.json`, removed duplicate `extra_groups`, cached `_read_agy()` per argv, cascaded vendor disable in `agents.py`, deterministic `resolve("agy")->gemini`, `--agent` in `gemini_dispatch.py`, `claude_agy` support in `ai_advisor.py`, `handoff_lease.py`, `jobs.py`, `plan_gate.py`, `skill_use.py`, `web_look.py`.
- Step 3 (`ec73aa43`): added `config/ai_promos.json` (Claude 0.5 offer Dec 22–Jan 4), split promo/normal fits (`fits_by_kind` + legacy `fits`), converted sparse kind with explicit basis/source, immediate boundary switch in `estimate()`/`format_line()`, `now` passed from `handoff_live.py`, one-line log on expired/malformed entries.
- Step 4–6 (`10cc5af4`, `94e5fdd7`): added `qc/checks/check_quota_share.py` (63/63), reconciled existing checks for 4 agents, updated `docs/systems.json` + built `docs/systems/` + changelog (`2026-12-24-quota-share.md`).
- Merge + verification (`68a9d5e7`, `4778bd96`): merged `origin/main` (`82167b8a`, incl. `#645`/`#646`/`#648`), rebuilt `docs/systems/` & `docs/CHANGELOG.md`, updated `qc/checks/check_stuck.py` for `claude_agy`, verified `tools/check_models.py` (5/5 offered).
- Verified green post-merge (local, `TMPDIR=%LOCALAPPDATA%\Temp`): `check_stuck` (27), `check_quota_share` (63), `check_ai_watch` (114), `check_ai_failover` (69), `check_token_budget` (38), `check_run_usage` (44), `check_ai_watch_lease` (44), `check_auto_dispatch` (41), `check_ai_completion` (73), `check_ai_calibration` (26), `check_plan_first` (76), `check_review_gate` (25), `check_web_look` (38), `check_ai_model_tiers` (65), `check_ai_dispatch` (37), `check_systems` (20), `check_changelog` (12), `check_handoff_first` (173).

## Next
- Owner (claude) reads the diff on `claude/quota-share-1224` and opens draft PR with `auto-merge` (per step 5: do not open PR). Paused (`Queue: paused`) so AI Watch does not relaunch extra turns while waiting for owner review.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 82167b8a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | Add claude_agy, order, drop duplicate extra_groups | modified | PASS check_quota_share, check_ai_failover, check_ai_watch_lease | 4dda06fa |
| `config/ai_model_tiers.json` | Add claude_agy tiers and advisor_tier | modified | PASS check_quota_share, check_ai_model_tiers | 4dda06fa |
| `config/ai_promos.json` | New promo schedule (Claude 0.5 Dec 22–Jan 4) | added | PASS check_quota_share | ec73aa43 |
| `docs/CHANGELOG.md` | Rebuilt change log (`changelog.py build`) | modified | PASS check_changelog | 68a9d5e7 |
| `docs/changelog/entries/2026-12-24-quota-share.md` | New change-log entry | added | PASS check_changelog | 94e5fdd7 |
| `docs/systems.json` | Register ai_promos.json and check_quota_share | modified | PASS check_systems | 68a9d5e7 |
| `docs/systems/agents.md` | Rebuilt system header (`systems.py build`) | modified | PASS check_systems | 68a9d5e7 |
| `docs/systems/ai-watch.md` | Rebuilt system header (`systems.py build`) | modified | PASS check_systems | 68a9d5e7 |
| `docs/systems/motion-smooth.md` | Rebuilt system header (`systems.py build`) | modified | PASS check_systems | 68a9d5e7 |
| `docs/systems/qc.md` | Rebuilt system header (`systems.py build`) | modified | PASS check_systems | 68a9d5e7 |
| `qc/checks/check_ai_calibration.py` | Match configured agent count in CALIBRATION | modified | PASS (26/26) | 10cc5af4 |
| `qc/checks/check_ai_completion.py` | Limit claude_agy in wait/backoff/untried fixtures | modified | PASS (73/73) | 10cc5af4 |
| `qc/checks/check_ai_failover.py` | Reconcile 4 agents, agy cache, extra_groups | modified | PASS (69/69) | 10cc5af4 |
| `qc/checks/check_ai_watch_lease.py` | Reconcile 4 agents and agy ping keying | modified | PASS (44/44) | 10cc5af4 |
| `qc/checks/check_auto_dispatch.py` | Limit claude_agy in isolated fixtures | modified | PASS (41/41) | 10cc5af4 |
| `qc/checks/check_quota_share.py` | New check for share, claude_agy, switches, promos | added | PASS (63/63) | 10cc5af4 |
| `qc/checks/check_stuck.py` | Include claude_agy in quota fixtures | modified | PASS (27/27) | 4778bd96 |
| `qc/lib/qc.py` | Update agents_any_work for claude_agy | modified | PASS check_ai_failover, check_ai_watch_lease | 10cc5af4 |
| `tools/ai_advisor.py` | Support claude_agy and pass agent=provider | modified | PASS check_quota_share, check_ai_model_tiers | 4dda06fa |
| `tools/gemini_dispatch.py` | Add --agent flag for switch, tiers, enter() | modified | PASS check_quota_share, check_ai_dispatch, check_ai_model_tiers | 4dda06fa |
| `tools/handoff_lease.py` | Map claude_agy vendor to claude | modified | PASS check_quota_share, check_ai_watch_lease | 4dda06fa |
| `tools/handoff_live.py` | Pass now to ai_calibration_lines | modified | PASS check_ai_calibration | ec73aa43 |
| `tools/limitwatch/agents.py` | Cascade vendor disable; deterministic resolve("agy") | modified | PASS check_quota_share, check_ai_watch, check_ai_failover | 4dda06fa |
| `tools/limitwatch/calibration.py` | Split promo/normal fits, convert sparse, log bad/expired | modified | PASS check_quota_share, check_ai_calibration | ec73aa43 |
| `tools/limitwatch/jobs.py` | Parse agy model and usage for claude_agy | modified | PASS check_quota_share, check_run_usage | 4dda06fa |
| `tools/limitwatch/lease_dispatch.py` | Use share.rank; claude_agy prefix | modified | PASS check_quota_share, check_auto_dispatch, check_ai_failover | 74427398 |
| `tools/limitwatch/quota.py` | Cache _read_agy per argv | modified | PASS check_ai_failover, check_ai_calibration | 4dda06fa |
| `tools/limitwatch/share.py` | New pure surplus + rank | added | PASS check_quota_share, check_auto_dispatch | 74427398 |
| `tools/plan_gate.py` | Vendor-based reviewer ordering | modified | PASS check_quota_share, check_plan_first | 9735199c |
| `tools/skill_use.py` | Treat claude_agy like gemini for agy logs | modified | PASS check_quota_share | 4dda06fa |
| `tools/web_look.py` | Allow claude_agy author; vendor reviewer order | modified | PASS check_quota_share, check_web_look | 4dda06fa |

## Facts found
- Quota buckets: `QuotaBucket.left_percent`, `.reset_at`; Claude's stored history has no reset time.
- `t.ok(cond, label, detail)` takes a detail; `t.eq` and `t.contains` do not.
- Pre-existing trap in `tools/limitwatch/completion.py:180`: `".local" in path.parts` checks the absolute path, so under AI Watch's `TMPDIR=.../.local/ai-scratch` temp repo files are skipped by `_hash_open_files`; running `check_token_budget`/`check_ai_completion` with standard `TMPDIR=%LOCALAPPDATA%\Temp` passes cleanly (untouched per scope).
- Skills used: `mice-verification`, `token-thrift`.
