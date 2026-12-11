---
date: 2026-12-11
kind: new
prs: -
area: tools
title: AI Watch records how much of the Claude 5-hour and weekly limit is used over time
---
Problem: no record of Claude 5-hour or weekly use over time, so a fast burn could not be placed in time.
Method: read `claude -p /usage` (no model call) and append every changed reading to `.local/ai_watch/quota_history.jsonl`.
Numbers: see docs/experiments/experiment-records.md (2026-12-11 Claude usage reader).
By: 2026-12-11 14:49 claude - AI Watch records how much of the Claude 5-hour and weekly limit is used over time
