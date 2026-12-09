---
date: 2026-12-09
kind: improved
prs: -
area: ai-rules
title: AI rules: no duplicate functions, Claude 3-tier models
---
Problem: copies of the same function waste tokens and runtime; no rule on Claude model split.
Method: new rule lines in AI_RULES.md and the 3 AI rule files; Opus hard / Sonnet normal / Haiku easy, Opus advisor.
Numbers: rule text only, no measurement.
By: 2026-12-09 13:13 claude - AI rules: no duplicate functions, Claude 3-tier models
Also: Codex and Gemini get a `normal` tier and `tools/ai_advisor.py` (read-only call to the hard model as advisor). No duplicate functions inside one app; copies across apps are allowed.
