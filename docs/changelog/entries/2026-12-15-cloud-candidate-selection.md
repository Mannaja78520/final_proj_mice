---
date: 2026-12-15
kind: new
prs: -
area: tools
title: Add conservative Cloud candidate selection to handoff live board
---
Problem: cloud-board-1213 Part 1 tracked explicit GitHub PRs but lacked conservative Cloud candidate selection to identify safe, unassigned pure-software tasks while excluding active leases, open PRs, protected rule/firmware paths, and hardware/lab tasks.
Method: Added data-driven selection rules in config/cloud_board.json, implemented cloud_candidates() with fail-closed eligible/blocked/unknown classification and actionable briefs in tools/handoff_live.py, rendered the summary on handoff.py board, and added regression tests in qc/checks/check_handoff_live.py.
By: 2026-12-15 03:20 gemini - Add conservative Cloud candidate selection to handoff live board
