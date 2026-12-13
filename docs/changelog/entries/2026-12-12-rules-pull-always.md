---
date: 2026-12-12
kind: improved
prs: -
area: hub
title: Rules: require pulling latest before editing any app and allow Photobooth edits
---
Problem: Shared AI rules only required git pull --ff-only on friend repos and kept Photobooth code frozen.
Method: Updated docs/ai_rules/safety_and_repos.md to require pulling latest before editing any app/repo, lifted the Photobooth code freeze, and rebuilt AI_RULES.md/CLAUDE.md/AGENTS.md/GEMINI.md.
Numbers: build_ai_rules.py exit 0; pending changed QC.
By: 2026-12-12 20:16 gemini - Rules: require pulling latest before editing any app and allow Photobooth edits
