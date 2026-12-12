---
date: 2026-12-12
kind: improved
prs: -
area: hub
title: Rules+Skills: add RL department pack/profile and DOM-first web check rule
---
Problem: RL/simulation tasks lacked a dedicated skill profile and rule pack, and web UI checks did not explicitly require DOM-first verification before screenshots.
Method: Added docs/ai_rules/packs/rl_experiments.md + rl profile in config/skills_packs.json, and added the DOM-first (eval/get text/errors) check rule to docs/ai_rules/packs/ui_design.md.
Numbers: build_ai_rules.py exit 0; pending changed QC.
By: 2026-12-12 21:12 gemini - Rules+Skills: add RL department pack/profile and DOM-first web check rule
