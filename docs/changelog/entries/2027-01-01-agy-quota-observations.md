---
date: 2027-01-01
kind: improved
prs: -
area: ai-watch
title: Record Claude-through-AGY quota observations and guard native Claude calibration
---
Problem: AI Watch dropped Antigravity Claude/GPT pool readings instead of recording local quota history, missed modern Claude `/usage` reset timestamps that include elapsed text or explicit years, and fit native Claude calibration slopes across rolling-file evictions, token counter drops, and unknown reset boundaries.
Method: Carried the selected AGY pool on `AgentQuota`, added observation-only `claude_agy` recording in `QuotaCalibrator` (deduplicated by pool and source timestamp with no tokens fabricated and no fit trained), updated Claude `/usage` reset parsing using `ResetClock.zone()`, and guarded native Claude calibration with `CLAUDE_BASIS = "claude-dedupe-guard-v1"` (preserving message deduplication and `claude*` filtering while adding verified reset-window matching, empty-refit clearing, and migration from unguarded `claude-dedupe-v1` state).
By: 2027-01-01 12:30 gemini - Record Claude-through-AGY quota observations and guard native Claude calibration
