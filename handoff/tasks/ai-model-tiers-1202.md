# ai-model-tiers-1202 — Tiered model routing for Codex and Gemini + immediate limit takeover

Owner: gemini
Status: done
Branch: claude/ai-model-tiers-1202
Updated: 2026-12-02 19:52 +0700

## Goal
Add data-driven tiered model selection (`config/ai_model_tiers.json`) for Codex (`gpt-6.2-terra` low/medium for simple tasks, `gpt-6.2-sol` medium for hard tasks) and Gemini (`gemini-4-carbon-low`/`medium` for simple tasks, `gemini-4-neon-medium` for hard tasks), wire `--tier simple|hard` into `tools/codex_dispatch.py` and `tools/gemini_dispatch.py`, record the rule and immediate Codex-limit-to-Gemini takeover in `docs/ai_rules/` (rebuilt via `tools/build_ai_rules.py`), and verify with `qc/checks/check_ai_model_tiers.py` + sabotage proof.

## Doing now
Committing verified changes and opening PR.

## Done
- Created `config/ai_model_tiers.json` as the single source of truth for Codex (`gpt-6.2-terra` low/medium vs `gpt-6.2-sol` medium) and Gemini (`gemini-4-carbon-low`/`medium` vs `gemini-4-neon-medium`).
- Updated `tools/codex_dispatch.py` and `tools/gemini_dispatch.py` to support `--tier simple|hard` (and fixed `gemini_dispatch.py` default from `gemini-4-neon-high`/`high` to `gemini-4-neon-medium`/`medium`).
- Updated `docs/ai_rules/` (`workflow_plan_qc.md`, `vendor/agents.md`, `vendor/claude.md`, `brief_style.md`) and regenerated `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `tools/ai_brief.txt` via `python tools/build_ai_rules.py`.
- Registered `config/ai_model_tiers.json` in `docs/systems.json`, rebuilt `docs/systems/`, added changelog entry, and added `qc/checks/check_ai_model_tiers.py`.
- Scoped QC (`check_ai_model_tiers`, `check_read_rules`, `check_changelog`, `check_systems`) passed 57/0; 4/4 sabotage mutations caught and restored green.

## Next
- Run full QC once shared QC slot is free (or via CI `quick-qc`), mark PR ready and merge.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `config/ai_model_tiers.json` | Single source of truth for Codex/Gemini simple vs hard tiers | verified | check_ai_model_tiers 57/0; 4/4 sabotage | pending |
| `tools/codex_dispatch.py` | Support `--tier simple|hard` from `config/ai_model_tiers.json` | verified | check_ai_model_tiers 57/0 | pending |
| `tools/gemini_dispatch.py` | Support `--tier simple|hard` and default to `gemini-4-neon-medium` | verified | check_ai_model_tiers 57/0; 4/4 sabotage | pending |
| `docs/ai_rules/workflow_plan_qc.md` | Add model tiers + immediate limit takeover rule | verified | build_ai_rules --check; check_read_rules | pending |
| `docs/ai_rules/vendor/agents.md` | Update Codex model routing to 6.2 Terra / 6.2 Sol | verified | build_ai_rules --check; check_read_rules | pending |
| `docs/ai_rules/vendor/claude.md` | Document `--tier simple|hard` and immediate Gemini takeover | verified | build_ai_rules --check; check_read_rules | pending |
| `docs/ai_rules/brief_style.md` | Note model tiers in shared rules summary | verified | build_ai_rules --check; check_read_rules | pending |
| `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `tools/ai_brief.txt` | Regenerated via `build_ai_rules.py` | verified | build_ai_rules --check; check_ai_model_tiers | pending |
| `docs/systems.json`, `docs/systems/agents.md`, `docs/systems/build.md` | Register config and rebuild system map | verified | check_systems; systems.py verify | pending |
| `docs/changelog/entries/2026-12-02-ai-model-tiers-1202.md`, `docs/CHANGELOG.md` | Changelog entry + rebuilt index | verified | check_changelog | pending |
| `qc/checks/check_ai_model_tiers.py` | New QC check for tier config, dispatchers, and generated rules | verified | 57/0; 4/4 sabotage caught | pending |
