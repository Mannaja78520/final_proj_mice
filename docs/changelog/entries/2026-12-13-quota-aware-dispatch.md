---
date: 2026-12-13
kind: improved
prs: -
area: coordination
title: Adjust AI dispatch concurrency to available quota
---
Problem: Queued work could fill fixed concurrency caps even when provider quota was low.
Method: Limit managed dispatch using configurable estimates by task difficulty and fresh provider quota; use conservative capacity for unknown quota or tier.
By: 2026-12-13 09:16 codex - Adjust AI dispatch concurrency to available quota
