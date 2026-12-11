---
date: 2026-12-11
kind: fixed
prs: -
area: qc
title: Full QC on main no longer fails on generated plan data
---
Problem: a test run rewrote a generated file, which then counted as a code change with no log entry.
Method: the generated plan data is not counted as code.
By: 2026-12-11 01:41 claude - Full QC on main no longer fails on generated plan data
