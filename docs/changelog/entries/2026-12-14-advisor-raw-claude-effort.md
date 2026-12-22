---
date: 2026-12-14
kind: improved
prs: -
area: tools
title: ai_advisor --raw for plan/split + Claude tier_effort
---
Problem: codex.plan and gemini.plan routed through ai_advisor.py injected the 25-line advisor wrapper into JSON split plans, and Claude tier_dispatch did not pass --effort.
Method: added --raw and --lines to tools/ai_advisor.py, wired --raw into codex.plan/gemini.plan, and added tier_efforts (low/medium/medium) to claude in config/ai_agents.json and tools/limitwatch/agents.py.
By: 2026-12-14 14:46 gemini - ai_advisor --raw for plan/split + Claude tier_effort
