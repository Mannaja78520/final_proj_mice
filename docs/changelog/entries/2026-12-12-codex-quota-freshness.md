---
date: 2026-12-12
kind: fixed
prs: -
area: tools
title: Read the latest Codex quota observation
---
Problem: An old Codex quota record could override a newer observation, and quoted tool output or replayed/superseded forked-rollout errors could trigger fake next-day limits.
Method: Compare observation times across recent sessions (stopping at the latest record per rollout) and reject non-event, replayed forked-turn, and superseded Codex limit entries.
By: 2026-12-12 10:29 codex - Read the latest Codex quota observation
By: 2026-12-12 10:39 gemini - Filter replayed forked-turn and superseded Codex limit notices and add regression tests
