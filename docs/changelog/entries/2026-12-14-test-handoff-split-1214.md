---
date: 2026-12-14
kind: new
prs: -
area: qc
title: Add QC check for handoff split_cmd and planner
---
Problem: `Planner.create` always branched from `origin/main` instead of the parent task branch, and `handoff.py split_cmd` had 0% QC coverage.
Method: Pass the parent task branch as `base` from `split_cmd` into `Planner.create` (falling back to `origin/main`), and add `qc/checks/check_handoff_split.py` with a temp bare-origin git repo and fake 3-part planner.
By: 2026-12-14 13:34 gemini - Add QC check for handoff split_cmd and planner
