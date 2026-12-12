---
date: 2026-12-12
kind: fixed
prs: -
area: coordination
title: Stop stale worktrees from downgrading git and Gemini guards
---
Problem: Stale checkouts and linked worktrees overwrote installed git and Gemini guards with older copies and wrote temporary worktree paths into Gemini hooks.json.
Method: Prefer origin/main guard bytes when HEAD is behind origin/main with no local guard edits, and resolve linked worktrees to the main checkout in gemini_guard.main_root().
Numbers: check_git_guard + check_gemini_guard 95/0; sabotage 1/1 and 2/2 caught (see docs/experiments/experiment-records.md).
By: 2026-12-12 19:22 gemini - Stop stale worktrees from downgrading git and Gemini guards
