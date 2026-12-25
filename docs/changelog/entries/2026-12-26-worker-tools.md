---
date: 2026-12-26
kind: improved
prs: -
area: docs
title: Claude workers load only the tools they use
---
Problem: Claude workers started by AI Watch loaded every built-in tool on every turn.
Method: pass --tools with the 16 tools a worker uses (ToolSearch kept); connectors, rules and memory unchanged.
Numbers: same real task, context tokens 620,637 -> 347,870 (-44%), hidden test passed both; one run per arm, docs/experiments/experiment-records.md.
By: 2026-12-26 00:57 claude - Claude workers load only the tools they use
