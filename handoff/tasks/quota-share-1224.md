# Share work by the quota that would be lost, and use the Claude pool inside agy

Owner:
Conversation: direct-202612240140
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 01:40 +0700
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
Files: `tools/limitwatch/share.py` (new), `tools/limitwatch/lease_dispatch.py`, `tools/limitwatch/calibration.py`, `tools/gemini_dispatch.py`, `config/ai_agents.json`, `config/ai_model_tiers.json`, `config/ai_promos.json` (new), the hard-coded agent names listed in step 2, `qc/checks/check_quota_share.py` (new), `docs/systems.json` plus the built `docs/systems/`, one change-log entry plus the built `docs/CHANGELOG.md`.

1. `tools/limitwatch/share.py`, pure functions, standard library, no file or network access.
   - `surplus(bucket, now)`: `left_percent` minus the percent of the window's time still to run. Positive = more quota than time, so some would be lost. None when `left_percent`, `reset_at` or the window length is unknown, or `reset_at` is in the past.
   - `rank(agent, quota, running, now)`: sort key, fewest running jobs first (this spreads the work), then the biggest surplus of the LONGEST window that is known, then the biggest `min_left_percent`, then the registry order. An unknown surplus counts as 0, never as best.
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

Never: touch the main checkout, restart AI Watch, start real AI jobs from a test, or push to main.

## Plan review

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- Quota buckets: `QuotaBucket.left_percent`, `.reset_at`; Claude's stored history has no reset time.
- `t.ok(cond, label, detail)` takes a detail; `t.eq` and `t.contains` do not.
