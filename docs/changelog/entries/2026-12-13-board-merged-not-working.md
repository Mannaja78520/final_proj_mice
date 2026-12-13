---
date: 2026-12-13
kind: fixed
prs: -
area: tools
title: Live board no longer shows a task as working after its PR merged
---
Problem: `handoff.py board` showed grill-one-round-1212 as running after PR #477 merged, then as a STALE lease.
Method: the board treats a task whose branch PR merged (and was not reopened or rewritten after the merge) as merged, not working; claim/dispatch unchanged.
Numbers: check_handoff_live 31 passed with the fix, 3 failed without it; see docs/experiments/experiment-records.md.
By: 2026-12-13 02:31 claude - Live board no longer shows a task as working after its PR merged
