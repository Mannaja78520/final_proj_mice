---
date: 2026-12-03
kind: improved
prs: -
area: tools
title: One shared AI_RULES.md holds the rules for Claude, Codex and Gemini
---
Problem: Codex and Gemini opened at E:/final_proj/mice (no rule files there) knew no rules. Measured 2026-12-03: both load AGENTS.md/GEMINI.md only when started inside mice_system.
Method: AI_RULES.md is generated from docs/ai_rules/ as the one complete shared file; VirtualBox facts added to shared memory.
