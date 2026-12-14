---
date: 2026-12-12
kind: improved
prs: -
area: hub
title: Rules: split department rules into docs/ai_rules/packs/ to cut startup tokens
---
Problem: AI_RULES.md, CLAUDE.md, AGENTS.md, and GEMINI.md loaded ~21.4 KB of department-specific rules on every turn.
Method: Split UI/design, QC/merge/tiers, and friend/public rules into on-demand docs/ai_rules/packs/*.md files and rebuilt all 4 AI entry files.
Numbers: AI_RULES.md reduced from 21,354 bytes to 12,221 bytes (-42.8%); changed QC 761/0 (47.2s).
By: 2026-12-12 20:35 gemini - Rules: split department rules into docs/ai_rules/packs/ to cut startup tokens
