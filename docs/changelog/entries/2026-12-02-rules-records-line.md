---
date: 2026-12-02
kind: improved
prs: -
area: tools
title: Every AI records its tests and measurements in the experiment records and proves each fix with a sabotaged QC check
---
Problem: the rule that every measurement is recorded with raw numbers and every fix is proven by sabotage was in no AI entry file, so Codex and Gemini jobs could skip it.
Method: one short line in CLAUDE.md, AGENTS.md, GEMINI.md and tools/ai_brief.txt (the shared rules generator will own it later).
