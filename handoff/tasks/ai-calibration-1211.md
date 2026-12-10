# Calibrate quota percent to tokens, per AI, and keep collecting

Owner: gemini:calib-1211
Conversation: 87eb786a-cd7a-43e4-9b56-03417aee1ea4
Lease-until: 2026-12-11 01:26 +0700
Status: doing
Updated: 2026-12-11 00:41 +0700
Branch: claude/ai-calibration-1211
Last commit: -
Plan: -

## Goal
User 2026-12-11: turn quota percent into tokens so work can be dispatched finely and nothing is wasted; gather the
data yourself and keep gathering it.

## Doing now
Finishing step 1: sabotage proof, commit, push, and PR with label `auto-merge`.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| config/ai_calibration.default.json | Default calibration & sources | uncommitted | check_ai_calibration (21 ok) | - |
| tools/limitwatch/calibration.py | QuotaCalibrator collector & fitter | uncommitted | check_ai_calibration (21 ok) | - |
| tools/limitwatch/watcher.py | Update calibration on tick() | uncommitted | check_ai_calibration, check_ai_watch | - |
| tools/handoff_live.py | Render CALIBRATION lines on board | uncommitted | check_ai_calibration (21 ok) | - |
| qc/checks/check_ai_calibration.py | Fakes-only QC check | uncommitted | check_ai_calibration (21 ok) | - |
| docs/systems.json | Add config/ai_calibration.default.json | uncommitted | check_systems (18 ok) | - |
| docs/systems/ai-watch.md | Rebuilt system header | uncommitted | check_systems (18 ok) | - |
| docs/changelog/entries/2026-12-11-ai-calibration.md | Changelog entry | uncommitted | changelog.py build | - |
| docs/CHANGELOG.md | Rebuilt changelog | uncommitted | changelog.py build | - |

## Facts found
- Codex logs (~/.codex/sessions/**/*.jsonl) hold tokens beside used_percent: 5h 1% ~ 0.69M tokens (p25..p75
  0.45..0.85M), weekly ~ 4.2M (3.0..5.1M); see experiment records 2026-12-11 on branch claude/triage-router-1210.
- `agy usage` gives Gemini and its Claude pool in percent; no token pairs exist yet. Claude Code logs under
  ~/.claude/projects hold tokens; no offline percent source is proven.
- Gemini local transcripts (~/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript.jsonl) log
  `input_tokens`, `cache_read_tokens`, `output_tokens`, `created_at`, `model` per step.

## Done
- Step 1: `QuotaCalibrator` (`tools/limitwatch/calibration.py`), `config/ai_calibration.default.json`, `Watcher.tick()` hook, `board` `== CALIBRATION` lines, `check_ai_calibration.py`.

## Next
2. After the Codex weekly reset (2026-12-11 19:09 +0700): one small fixed task set on gpt-6-luna, gpt-6.1-terra and
   gpt-6.2-sol low; record tokens, percent and pass/fail. Stop below 20% of the weekly window.

## Blocked
- nothing
