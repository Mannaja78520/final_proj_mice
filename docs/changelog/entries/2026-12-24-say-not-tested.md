---
date: 2026-12-24
kind: new
prs: -
area: tools
title: Require a filled Not run line on pull requests with code
---
Problem: Only 32 of 142 merged pull requests with code since 2026-12-11 stated what was not run.
Method: Added Checks run: and Not run: lines to the PR template, tools/pr_body.py reading GITHUB_EVENT_PATH (skipping notes-only and older branches), ci.yml step, and qc/checks/check_pr_body.py.
Numbers: 32 of 142 PRs reported what was not run before this check.
By: 2026-12-24 00:43 gemini - Add PR body Not run check, template lines, CI step, and QC check
