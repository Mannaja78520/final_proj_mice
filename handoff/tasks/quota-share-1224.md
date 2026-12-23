# Share work by the quota that would be lost, and use the Claude pool inside agy

Owner: gemini
Queue-reason: waiting for provider capacity
Queue: auto
Conversation: auto-202612231930
Lease-until: 2026-12-24 03:15 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 02:30 +0700
Branch: claude/quota-share-1224
Last commit:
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
Files: `tools/limitwatch/share.py` (new), `tools/limitwatch/lease_dispatch.py`, `tools/limitwatch/calibration.py`, `tools/gemini_dispatch.py`, `config/ai_agents.json`, `config/ai_model_tiers.json`, `config/ai_promos.json` (new), `tools/limitwatch/agents.py`, `tools/limitwatch/quota.py`, `tools/ai_advisor.py`, `tools/handoff_live.py`, `qc/lib/qc.py`, `qc/checks/check_ai_failover.py`, `qc/checks/check_ai_watch_lease.py`, `qc/checks/check_auto_dispatch.py`, the hard-coded agent names listed in step 2, `qc/checks/check_quota_share.py` (new), `docs/systems.json` plus the built `docs/systems/`, one change-log entry plus the built `docs/CHANGELOG.md`.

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

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- Quota buckets: `QuotaBucket.left_percent`, `.reset_at`; Claude's stored history has no reset time.
- `t.ok(cond, label, detail)` takes a detail; `t.eq` and `t.contains` do not.
