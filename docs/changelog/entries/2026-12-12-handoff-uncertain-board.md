---
date: 2026-12-12
kind: fixed
prs: -
area: coordination
title: Pause task claims when live state is uncertain
---
Problem: Task checks could trust stale or conflicting branch data.
Method: Pause task decisions when fetch fails, task copies conflict, live leases clash, or the task is blocked or waiting.

By: 2026-12-12 23:10 codex - Pause task claims when live state is uncertain
