---
date: 2026-12-27
kind: fixed
prs: -
area: tools
title: AI Watch bases quota estimates on rounds from distinct tasks
---
Problem: Several rounds of one task could produce an estimate large enough to keep other work queued across quota resets.
Method: Estimate from at least three distinct tasks and flag forecasts that exceed a full quota window. When no eligible provider fits, report which windows are holding up a tracked task or its independent review.
Fixed before: no
By: 2026-12-27 18:38 codex - AI Watch bases quota estimates on rounds from distinct tasks
