---
date: 2026-12-21
kind: fixed
prs: -
area: tools
title: Pause auto-merge after persistent conflicts
---
Problem: A conflicting PR could keep its auto-merge label indefinitely, with no actionable status.
Method: Persist one trusted bot tracker, pause auto-merge after one hour of confirmed conflict, preserve the branch, and explain the repair/QC/relabel step.
Numbers: Fake GitHub workflow tests cover first observation, repeated sweep, expiry, relabel, resolution, unknown mergeability and concurrent repair.
By: 2026-12-21 02:56 codex - Pause auto-merge after persistent conflicts
