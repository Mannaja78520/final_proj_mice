---
date: 2026-12-10
kind: new
prs: -
area: tools
title: Apps can be split into their own repos
---
Problem: every app lived inside one repo, so none could be installed, updated or worked on by itself.
Method: `tools/split_app.py <id> <dir>` writes an app as its own repo (rules, code map, lang, Help, pinned runtime lock, own QC, `run_alone.py`); list and order in `config/split_apps.json`. Pilot `ai-status` passes its own QC and runs alone from the new tree.
By: 2026-12-10 09:00 claude - Apps can be split into their own repos
