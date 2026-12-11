---
date: 2026-12-10
kind: improved
prs: -
area: tools
title: One AI watcher per repo across all branches and worktrees
---
Problem: The watcher only read its own checkout's handoff/tasks and ran jobs there, and every worktree could start its own watcher.
Method: Added tools/limitwatch/worktrees.py to keep watcher pid/state/log in the main worktree, discover queued and just-lapsed tasks across all branches/worktrees via handoff_live.task_copies, and run each job in its branch's worktree (creating one if missing, refusing main).
By: 2026-12-10 23:53 gemini - One AI watcher per repo across all branches and worktrees
