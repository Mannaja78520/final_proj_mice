---
date: 2026-12-14
kind: fixed
prs: -
area: tooling
title: Guard children.kill_tree against missing pid and add Windows paths QC check
---
Problem: children.kill_tree raised AttributeError when a process object lacked pid, and Windows-only paths (kill_tree with a real process + installer --dry-run) had no dedicated QC check.
Method: Guarded proc.pid in main_python/children.py kill_tree and added qc/checks/check_windows_paths.py (registered in windowsOnly).
By: 2026-12-14 13:33 gemini - Guard children.kill_tree against missing pid and add Windows paths QC check
