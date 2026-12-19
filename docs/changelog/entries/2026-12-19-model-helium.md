---
date: 2026-12-19
kind: improved
prs: -
area: tools
title: Gemini jobs use Helium; models checked daily
---
Problem: Gemini Helium appeared in agy on 2026-12-18 (30% less quota per task than Hydrogen, Google's claim); nothing told us when a model id appears or disappears.
Method: simple and normal Gemini tiers use gemini-helium-low/medium; tools/check_models.py compares config ids with agy models once a day and writes .local/model_check.md.
By: 2026-12-19 13:07 claude - Gemini jobs use Helium; models checked daily
