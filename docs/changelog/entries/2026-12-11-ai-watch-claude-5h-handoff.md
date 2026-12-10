---
date: 2026-12-11
kind: fixed
prs: -
area: tools
title: Fix AI Watch Claude 5-hour limit detection and Gemini dispatch handoff
---
Problem: AI Watch missed Claude's "5-hour limit" wording, pinger failed with WinError 2 on ~/.local/bin and .cmd shims, and Gemini dispatch conflicted with effort=low when given an explicit work model.
Method: Widen Claude limit_patterns to [a-zA-Z0-9 -]*, resolve CLI executables in pinger only for real Popen, default Gemini work model to gemini-4-neon-medium, and infer effort from explicit model suffix in gemini_dispatch.py.
By: 2026-12-11 03:34 gemini - Fix AI Watch Claude 5-hour limit detection and Gemini dispatch handoff
