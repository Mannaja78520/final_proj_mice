---
date: 2026-12-12
kind: improved
prs: -
area: hub
title: Rules: enforce 1-app-per-task and handoff.py split for multi-app work
---
Problem: AI_RULES.md did not forbid bundling multiple unrelated apps into one task or direct AIs to run tools/handoff.py split for multi-app work.
Method: Added the 1-app-per-task and handoff.py split rule to docs/ai_rules/start_here.md and rebuilt AI_RULES.md/CLAUDE.md/AGENTS.md/GEMINI.md.
Numbers: build_ai_rules.py exit 0; pending changed QC.
By: 2026-12-12 22:01 gemini - Rules: enforce 1-app-per-task and handoff.py split for multi-app work
