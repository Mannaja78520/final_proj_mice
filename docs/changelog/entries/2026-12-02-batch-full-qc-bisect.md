---
date: 2026-12-02
kind: improved
prs: -
area: tools
title: Batch full QC: one full run for all ready PRs, bisect to the PR that breaks it
---
Problem: A full QC (7-25 min) ran once per PR, so ready PRs waited in a queue.
Method: PRs labelled batch-ready are merged in a temp worktree and full QC runs once (tools/batch_land.py); if red it bisects to the breaking PR, which goes back to its owner while the rest merge.
Numbers: 8 PRs all good 8 runs -> 1; one bad PR in 16: 16 runs -> 7; 3/3 sabotages caught (modelled with T=406 s, fakes only).
