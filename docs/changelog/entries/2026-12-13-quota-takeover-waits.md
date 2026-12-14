---
date: 2026-12-13
kind: fixed
prs: -
area: tooling
title: Wait for proof before quota handoff
---
Problem: Quota exhaustion could trigger a task takeover while its previous worker still runs.
Method: Wait for a verifiable stop before reassigning an owned task.
Numbers: See the watcher regression checks and experiment records.
By: 2026-12-13 09:21 codex - Wait for proof before quota handoff
