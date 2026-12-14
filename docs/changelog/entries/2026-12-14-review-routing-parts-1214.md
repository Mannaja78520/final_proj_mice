---
date: 2026-12-14
kind: new
prs: -
area: tools
title: Bounded reviewer brief and per-round token usage logging
---
Problem: Reviewer tasks received full handoff prompts without a bounded diff brief, and dispatched runs did not record per-round token usage.
Method: Added `build_review_brief` in `tools/limitwatch/brief.py` (wired into `lease_dispatch.py` for `Role: reviewer`) and `parse_token_usage`/`record_run_usage` in `tools/limitwatch/jobs.py` (wired into `completion.py`).
By: 2026-12-14 14:52 gemini - Bounded reviewer brief and per-round token usage logging
