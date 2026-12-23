---
date: 2026-12-24
kind: improved
prs: -
area: tools
title: Share AI work by quota surplus, add claude_agy pool, and split promo calibration
---
Problem: Auto-dispatch ignored reset times, left the Antigravity Claude pool unused, and mixed promo with normal calibration samples.
Method: Added pure surplus ranking in share.py, registered claude_agy with vendor independence and switch cascade, cached agy usage, and split promo/normal fits via config/ai_promos.json.
By: 2026-12-24 02:47 gemini - Share AI work by quota surplus, add claude_agy pool, and split promo calibration
