---
date: 2026-12-31
kind: fixed
prs: -
area: AI Watch
title: Keep Gemini quota estimates separate from other AGY models
---
Problem: Shared AGY logs counted other models toward Gemini usage. Rotating logs could also distort quota estimates.
Method: Count only Gemini rows, retain evicted totals, and start fresh after a counter drop or an upgrade from mixed data.
Numbers: The mixed fixture counted 35 Gemini tokens out of 185 total. See docs/experiments/experiment-records.md.
Fixed before: no
By: 2026-12-31 19:23 codex - Keep Gemini quota estimates separate from other AGY models
