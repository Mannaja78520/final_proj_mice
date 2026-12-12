---
date: 2026-12-12
kind: improved
prs: -
area: hub
title: Skills: add department profiles, last30days on-demand, and conditional new lib/font rule
---
Problem: Loading all skills on every turn wasted tokens and overlapped, and the rules banned any new library/font even when genuinely needed.
Method: Added department/task profiles in config/skills_packs.json (pruning redundant packs, adding last30days as on-demand only), updated docs/ai_rules/ to allow new libraries/fonts when genuinely needed, and rebuilt AI rule files.
Numbers: Installed last30days at ~/.agents/skills/last30days; build_ai_rules.py exit 0; pending changed QC.
By: 2026-12-12 20:24 gemini - Skills: add department profiles, last30days on-demand, and conditional new lib/font rule
