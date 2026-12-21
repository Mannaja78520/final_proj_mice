---
date: 2026-12-21
kind: improved
prs: -
area: tools
title: Record requested AI model and effort, add Claude advisor
---
Problem: Per-round token records lacked the model request, effort and elapsed time; Claude could not be selected as advisor.
Method: Resolve provider requests from the existing model config, store requested fields and measured elapsed time, and support Claude plan-only advice.
Numbers: Synthetic checks cover all configured provider tiers, read-only advisor arguments, exact requested fields and unknown prior usage.
By: 2026-12-21 13:46 codex - Record requested AI model and effort, add Claude advisor
