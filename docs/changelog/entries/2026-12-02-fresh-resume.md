---
date: 2026-12-02
kind: improved
prs: -
area: tools
title: Fresh lean sessions on limit reset
---
Problem: after a usage-limit reset an AI resumed its old long conversation and re-read everything (23% of a Claude limit in one resume, 2026-12-02).
Method: a resume starts a fresh short session from the board line + task file + ai_brief only (config/ai_agents.json fresh_resume).
Numbers: resume input ~20,993 -> ~2,052 tokens (-90.2%), docs/experiments/experiment-records.md.
