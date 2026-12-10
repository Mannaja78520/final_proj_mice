---
date: 2026-12-10
kind: improved
prs: -
area: tools
title: Split app repos get CI and can be updated from the template
---
Problem: the new app repos had no CI and no way to take later template changes.
Method: every generated repo carries .github/workflows/qc.yml (runs its own qc/run_qc.py); `tools/publish_split.py --update --apply` pushes one new commit per repo. All 5 repos updated; their CI runs are green (gacha still running when checked).
By: 2026-12-10 15:34 claude - Split app repos get CI and can be updated from the template
