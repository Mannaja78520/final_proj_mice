---
date: 2026-12-27
kind: fixed
prs: -
area: tools
title: Stop hook warns about unpushed commits from parent folder
---
Problem: Stop hook (`tools/end_guard.py`) returned nothing when a chat opened the parent folder above the repo (`E:/final_proj/MICE`) because that folder is not a git repo.
Method: When `cwd` is not a git repo, check the main checkout (`mice_system`/`final_proj_mice` or `end_guard.py`'s own checkout if directly under `cwd`) and any `.staging` worktree referenced in the current turn of `transcript_path`, while leaving friend repos ignored and asking once per commit head.
Numbers: -
Fixed before: no
By: 2026-12-27 18:36 gemini - Stop hook warns about unpushed commits from parent folder
