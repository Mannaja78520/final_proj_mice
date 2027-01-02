---
date: 2027-01-03
kind: improved
prs: -
area: tools
title: Attach Ponytail and skill profiles (--profile / --skill) to local_ai jobs
---
Problem: Local model jobs in tools/local_ai.py ran with --safe-mode and a 5-line prompt, without Ponytail lean-code rules or task-matching skills from config/skills_packs.json.
Method: Load docs/ai_rules/lean_code.md into the coding system prompt and add --profile / --skill flags resolving SKILL.md paths from config/skills_packs.json (with --add-dir for external roots, turn-1 read instruction, and unit tests in check_local_ai.py).
By: 2027-01-03 00:38 gemini - Attach Ponytail and skill profiles (--profile / --skill) to local_ai jobs
