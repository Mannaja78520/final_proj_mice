---
date: 2026-12-14
kind: improved
prs: -
area: tools
title: Add Challenge unclear or risky asks first to ai_brief and dispatch prompts
---
Problem: workers and cheap models defaulted to passive agreement without challenging unclear or risky instructions.
Method: added 'Challenge unclear or risky asks first.' to docs/ai_rules/brief_style.md (tools/ai_brief.txt) and config/ai_agents.json (fresh_resume, unattended) without moving the top 6 rules.
By: 2026-12-14 14:53 gemini - Add Challenge unclear or risky asks first to ai_brief and dispatch prompts
