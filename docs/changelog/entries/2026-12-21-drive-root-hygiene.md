---
date: 2026-12-21
kind: improved
prs: -
area: tools
title: Report unexpected drive root additions and route AI scratch locally
---
Problem: Managed AI commands could leave temporary files outside the worktree and root additions were untracked.
Method: Capture a read-only baseline and report new root entries while routing managed temporary files into the worktree.
By: 2026-12-21 03:02 codex - Report unexpected drive root additions and route AI scratch locally
