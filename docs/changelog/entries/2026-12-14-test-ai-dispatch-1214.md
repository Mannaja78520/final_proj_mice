---
date: 2026-12-14
kind: new
prs: -
area: qc
title: Add QC check for AI dispatchers
---
Problem: tools/codex_dispatch.py DB/backup/rollout logic and tools/gemini_dispatch.py CLI/log/exit-code handling had no dedicated QC check.
Method: Added qc/checks/check_ai_dispatch.py using isolated temp HOME/USERPROFILE, fake SQLite state_5.sqlite, and mocked agy CLI runs.
By: 2026-12-14 13:32 gemini - Add QC check for AI dispatchers
