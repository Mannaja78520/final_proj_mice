---
date: 2026-12-03
kind: fixed
prs: -
area: tools
title: Auto-merge works again: it checks labelled PRs every 10 minutes instead of using the blocked PR event
---
Problem: from 2026-12-03 03:48 UTC every pull_request_target run of auto-merge ended in startup_failure (0 jobs), so labelled PRs such as #344 had to be merged by hand. Cause (run page): GitHub now restricts pull_request_target on public repositories by default.
Method: removed pull_request_target; a 10-minute schedule and a manual run re-check every open PR labelled auto-merge with the same rules; CI finishing still merges at once.
