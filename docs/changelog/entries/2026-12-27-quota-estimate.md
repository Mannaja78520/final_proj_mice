---
date: 2026-12-27
kind: fixed
prs: -
area: tools
title: AI Watch bases quota estimates on rounds from distinct tasks
---
Problem: Several rounds of one task could produce an estimate large enough to keep other work queued across quota resets.
Method: Estimate from at least three distinct tasks, flag forecasts that exceed a full quota window, and report which windows block a tracked task when no provider can start it.
Fixed before: no
By: 2026-12-27 18:38 codex - AI Watch bases quota estimates on rounds from distinct tasks
