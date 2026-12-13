---
date: 2026-12-12
kind: improved
prs: -
area: hub
title: Wire web/UI/motion skills manifest (config/skills_packs.json) and CLIs into AI rules
---
Problem: Newly installed web/UI/motion skill packs and CLIs (impeccable, animation-performance, fix-layout-shift, review-animations, agent-browser, hyperframes) were not listed in MICE rules or a portable registry.
Method: Added config/skills_packs.json manifest with install commands, wired the full web/motion skill set into docs/ai_rules/ and Prasan config/orchestrator.md, and installed/tested agent-browser and hyperframes CLIs.
Numbers: agent-browser 0.45.0 live open/get/close ok; hyperframes v0.10.38 doctor ok.
By: 2026-12-12 20:03 gemini - Wire web/UI/motion skills manifest (config/skills_packs.json) and CLIs into AI rules
