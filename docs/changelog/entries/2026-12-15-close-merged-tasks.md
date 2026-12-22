---
date: 2026-12-15
kind: improved
prs: -
area: tools
title: Close 67 merged task files in handoff/tasks
---
Problem: 67 task files in handoff/tasks/ remained open on main after their PRs merged, cluttering handoff.py board and inflating rc_watchdog DoingTasks counts.
Method: Removed the 67 cleanly merged task files reported by handoff.py board --all while retaining the 3 blocked tasks with active follow-ups (cloud-board-1213, mice-ids-1210, split-apps-repos-1210).
By: 2026-12-15 01:42 gemini - Close 67 merged task files in handoff/tasks
