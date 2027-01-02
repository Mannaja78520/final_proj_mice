---
date: 2027-01-02
kind: improved
prs: -
area: ai
title: AI Watch: choose Codex and Claude effort by execution phase
---
Problem: Managed Codex and native Claude hard/architect implementation jobs always started at high effort, burning quota on routine first tries.
Method: Added `first_try_efforts` (hard/architect medium) in `config/ai_agents.json` and `full_effort: true` for planner in `config/ai_roles.json`; first managed implementation tries use medium on the same model while explicit planning, advisors, failed tries, and no-progress escalations use high and preserve it across handoff/wake, leaving Gemini and `claude_agy` unchanged.
Late plan: claude_agy stopped early (NEAR_LIMIT) and AI Watch committed WIP fc032b268 before the full file plan and plan review were committed.
By: 2027-01-02 06:42 gemini - AI Watch: choose Codex and Claude effort by execution phase
