---
date: 2026-12-23
kind: fixed
prs: -
area: ai-watch
title: Start AI Watch from the main worktree code and config
---
Problem: Starting AI Watch from a linked task worktree ran that worktree's `tools/ai_watch.py` and `config/ai_watch.json` instead of the main worktree's code and config.
Method: Added `main_file()` using `main_worktree()` and wired `launch_spec()`, `ensure_running()`, `cmd_start()`, `load_cfg()`, and `make()` to prefer the main worktree's script and config, falling back to the local copy when no main worktree file exists.
By: 2026-12-23 23:04 gemini - Start AI Watch from the main worktree code and config
