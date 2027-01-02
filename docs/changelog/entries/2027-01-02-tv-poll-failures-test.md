---
date: 2027-01-02
kind: new
prs: -
area: hub
title: Test TV page poll failures and motion button disable/enable
---
Problem: TV page poll() failure modes (/api/dev/status, /api/play, /api/modules 500) and motion button disable/enable recovery had no browser QC check.
Method: Add qc/checks/check_tv_poll_failures.py (written by local model Muse, verified with judge_break.py green on product and red on 3 intentional breaks, reviewed by Gemini).
By: 2027-01-02 17:23 gemini - Test TV page poll failures and motion button disable/enable
