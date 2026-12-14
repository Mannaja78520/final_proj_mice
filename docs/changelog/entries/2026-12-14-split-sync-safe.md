---
date: 2026-12-14
kind: fixed
prs: -
area: tools
title: App repos: a sync no longer deletes a repo's own files and keeps the full AI rule set
---
Problem: the 2026-12-11 `publish_split.py --update` deleted every file the split repo had added itself; it wiped the full AI rule set (user-requested PR #1) from 5 app repos, and it pushed straight to their main.
Method: the build writes the full shared rules + AI_RULES.md and a .mice-split.json record of its files; a sync changes or deletes only files that record says it wrote and nobody edited, keeps the rest, and opens a draft PR on a new branch.
By: 2026-12-14 05:19 claude - App repos: a sync no longer deletes a repo's own files and keeps the full AI rule set
