---
date: 2026-12-03
kind: fixed
prs: -
area: tools
title: Batch merge no longer stalls on the shared records and generated docs, and lands PRs one at a time
---
Problem: three batch runs in a row (2026-12-02/03) landed nothing: every PR appends to experiment-records.md and rebuilds CHANGELOG.md / docs/systems, so any two PRs 'conflicted', and GitHub could not merge the next PR after the first landed.
Method: config/batch_qc.json autoResolve unions append-only files and rebuilds generated ones (any other conflict still goes back to the owner); --apply lands good PRs one at a time (merge main into the PR, push, label, wait for the merge).
Numbers: check_batch_land 15/15 with real throwaway git repos; sabotage of each new part caught.
