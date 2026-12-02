# ai-model-tiers-1202 — Tiered model routing for Codex and Gemini + immediate limit takeover + batch full QC

Owner: gemini
Conversation: 15d5d571-034a-4d53-98c5-1d6aa2595d84
Lease-until:
Status: done
Updated: 2026-12-02 20:39 +0700
Branch: claude/ai-model-tiers-1202
Last commit: 392556ae
Plan: A61-1202

## Goal
Add data-driven tiered model selection (`config/ai_model_tiers.json`) for Codex (`gpt-6.2-terra` low/medium for simple tasks, `gpt-6.2-sol` medium for hard tasks) and Gemini (`gemini-4-carbon-low`/`medium` for simple tasks, `gemini-4-neon-medium` for hard tasks), wire `--tier simple|hard` into `tools/codex_dispatch.py` and `tools/gemini_dispatch.py`, record tiered routing, immediate Codex-limit-to-Gemini takeover, and Batch Full QC (confirm with Claude after 21:00 reset) in `docs/ai_rules/` (rebuilt via `tools/build_ai_rules.py`), and verify with `qc/checks/check_ai_model_tiers.py` + sabotage proof.

## Doing now
Rebuilding AI rules with Batch Full QC rule, verifying `check_handoff` + `check_ai_model_tiers` + `check_read_rules`, and pushing PR #324.

## File status
Baseline: 8019e243.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_model_tiers.json` | Single source of truth for Codex/Gemini simple vs hard tiers | verified | check_ai_model_tiers; 4/4 sabotage | 4b6914ac |
| `tools/codex_dispatch.py` | Support `--tier simple|hard` from `config/ai_model_tiers.json` | verified | check_ai_model_tiers | 4b6914ac |
| `tools/gemini_dispatch.py` | Support `--tier simple|hard` and default to `gemini-4-neon-medium` | verified | check_ai_model_tiers; 4/4 sabotage | 4b6914ac |
| `docs/ai_rules/workflow_plan_qc.md` | Add model tiers, immediate limit takeover, and Batch Full QC rule | verified | build_ai_rules --check; check_read_rules | this checkpoint |
| `docs/ai_rules/vendor/agents.md` | Update Codex model routing to 6.2 Terra / 6.2 Sol | verified | build_ai_rules --check; check_read_rules | 4b6914ac |
| `docs/ai_rules/vendor/claude.md` | Document `--tier simple|hard` and immediate Gemini takeover | verified | build_ai_rules --check; check_read_rules | 4b6914ac |
| `docs/ai_rules/brief_style.md` | Note model tiers in shared rules summary | verified | build_ai_rules --check; check_read_rules | 4b6914ac |
| `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `tools/ai_brief.txt` | Regenerated via `build_ai_rules.py` | verified | build_ai_rules --check; check_ai_model_tiers | this checkpoint |
| `docs/systems.json`, `docs/systems/agents.md`, `docs/systems/build.md`, `docs/systems/qc.md` | Register config/check and rebuild system map | verified | check_systems; CI quick-qc | 392556ae |
| `docs/changelog/entries/2026-12-02-ai-model-tiers-1202.md`, `docs/CHANGELOG.md` | Changelog entry + rebuilt index | verified | check_changelog | 4b6914ac |
| `qc/checks/check_ai_model_tiers.py` | New QC check for tier config, dispatchers, and generated rules | verified | 57/0 scoped QC; 4/4 sabotage caught | 4b6914ac |
| `handoff/tasks/ai-model-tiers-1202.md` | Handoff task file | verified | check_handoff | this checkpoint |

## Facts found
- `tools/gemini_dispatch.py` previously defaulted to `gemini-4-neon-high` / `high`; now defaults to `gemini-4-neon-medium` / `medium` via `config/ai_model_tiers.json`.
- Full PC QC (`task-184`) passed 11,664 assertions; only failures were missing template fields here (fixed) and the pre-existing Logitech BRIO camera name language check (fixed in PR #322).

## Done
- Implemented `config/ai_model_tiers.json`, updated both dispatchers, updated `docs/ai_rules/` + rebuilt generated files, added `check_ai_model_tiers.py` (4/4 sabotage caught), ran full QC (11,664 passed), and added the Batch Full QC rule.

## Next
1. Push PR #324, confirm CI `quick-qc` passes, mark ready + add `auto-merge`.
2. After Claude resets (21:00), ask Claude to confirm the Batch Full QC rule.

## Blocked
- nothing
