---
date: 2026-12-23
kind: fixed
prs: -
area: qc
title: QC refuses a check name that does not exist
---
Problem: a mistyped check name ran nothing and still ended with "QC PASS 0 passed, 0 failed". The drive guard check also failed in every AI Watch worker, whose temp folder sits inside its worktree.
Method: run_qc.py names the unknown check and exits 2 before it waits for the run lock. The drive guard check now uses the drive root as its unmanaged folder. The hung-check test waits up to 10 seconds for the killed process to go, not a fixed 1.
By: 2026-12-23 19:53 claude - QC refuses a check name that does not exist
