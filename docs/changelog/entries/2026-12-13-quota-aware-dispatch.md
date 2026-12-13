---
date: 2026-12-13
kind: improved
prs: -
area: coordination
title: Adjust AI dispatch concurrency to available quota
---
Problem: Queued work could fill fixed concurrency caps even when provider quota was low.
Method: Limit managed dispatch using configurable task weights and fresh provider quota. Use conservative capacity for stale or missing quota. Serialize local automatic and manual dispatch so they cannot reserve the same capacity.
By: 2026-12-13 09:16 codex - Adjust AI dispatch concurrency to available quota
