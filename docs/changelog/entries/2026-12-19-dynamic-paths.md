---
date: 2026-12-19
kind: improved
prs: -
area: tools
title: No PC-specific paths in code or config
---
Problem: files installed on the NUC pointed at laptop paths (E:/final_proj, a .staging worktree, a D: models folder).
Method: paths now come from the script's own place, env vars or git-ignored .local/; scheduled-task installers point at the main checkout; new check_machine_paths fails on new ones.
By: 2026-12-19 13:34 claude - No PC-specific paths in code or config
