---
date: 2026-12-03
kind: fixed
prs: -
area: tools
title: Auto-merge also sweeps every 10 minutes, so a PR is merged even when the PR event fails to start
---
Problem: from 2026-12-03 03:48 UTC every pull_request_target run of auto-merge ended in startup_failure (0 jobs), so labelled PRs such as #344 had to be merged by hand.
Method: added a 10-minute schedule and a manual run that re-check every open PR labelled auto-merge with the same green-checks rule.
