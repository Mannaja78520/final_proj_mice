---
date: 2026-12-11
kind: fixed
prs: -
area: system
title: A split app repo now gets its code map in the first commit
---
Problem: the code map was written after staging, so two app repos failed their checks on a missing file.
Method: tools/split_app.py stages CODE_MAP.md after writing it; check_split_app looks at the staged list.
By: 2026-12-11 17:31 claude - A split app repo now gets its code map in the first commit
