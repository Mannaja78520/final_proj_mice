---
date: 2026-12-13
kind: fixed
prs: #486
area: coordination
title: Remove the finished Prasan Help task files and keep their follow-ups
---
Problem: After PRs #479 and #463 merged, their task files stayed on main; one still said "doing" with an ended lease, so the board showed a stale task another AI could redo, and the other held the only note of two follow-ups.
Method: Moved the two follow-ups into new task files (prasan-plan-recovery-1213, lang-default-rollout-1213), then removed both finished task files with tools/handoff.py done.
By: 2026-12-13 08:24 claude - Remove the finished Prasan Help recovery task → 2026-12-13 08:40 claude - Move #463 follow-ups to new task files and remove its task file
