# Calibrate quota percent to tokens, per AI, and keep collecting

Owner: gemini:calib-1211
Conversation: -
Lease-until:
Status: todo
Updated: 2026-12-11 00:35 +0700
Branch: claude/ai-calibration-1211
Last commit: -
Plan: -

## Goal
User 2026-12-11: turn quota percent into tokens so work can be dispatched finely and nothing is wasted; gather the
data yourself and keep gathering it.

## Doing now
Waiting for a free slot.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- Codex logs (~/.codex/sessions/**/*.jsonl) hold tokens beside used_percent: 5h 1% ~ 0.69M tokens (p25..p75
  0.45..0.85M), weekly ~ 4.2M (3.0..5.1M); see experiment records 2026-12-11 on branch claude/triage-router-1210.
- `agy usage` gives Gemini and its Claude pool in percent; no token pairs exist yet. Claude Code logs under
  ~/.claude/projects hold tokens; no offline percent source is proven.

## Done
- -

## Next
1. A collector in tools/limitwatch (plain code, no AI calls, no extra quota): fit Codex from logs; for Gemini and
   Claude find any token source, else log percent snapshots beside token counts from now on. Store results with error
   range in a gitignored file, tracked defaults in config/ai_calibration.default.json; show one line per AI on the
   board; the watcher updates it. QC check with fakes, sabotage proof, change log, PR with label auto-merge.
2. After the Codex weekly reset (2026-12-11 19:09 +0700): one small fixed task set on gpt-6-luna, gpt-6.1-terra and
   gpt-6.2-sol low; record tokens, percent and pass/fail. Stop below 20% of the weekly window.

## Blocked
- nothing
