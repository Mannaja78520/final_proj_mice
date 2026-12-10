---
date: 2026-12-11
kind: fixed
prs: -
area: tooling
title: Watcher skips merged or held tasks and records baseline on first start
---
Problem: On first start the AI watcher could try to reassign tasks whose PR/branch was already merged, deleted on main (resurrected by stale worktrees), or freshly claimed by another process.
Method: Treat merged branches/PRs and on-main done files as done, filter deleted-on-main tasks from stale worktrees, resolve the newest copy across branches with unsure-skip guards, protect active live leases, and make the first watcher tick observe-only.
By: 2026-12-11 00:34 gemini - Watcher skips merged or held tasks and records baseline on first start
