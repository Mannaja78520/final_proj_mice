---
date: 2026-12-28
kind: fixed
prs: -
area: tools
title: AI Watch saves progress when a worker stalls
---
Problem: Stalled workers could lose local edits and their successors could repeat the same investigation.
Method: Save owned edits and carry verified findings into a fresh attempt. Show safe activity counts for Claude, Codex and Gemini.
Fixed before: no
By: 2026-12-28 17:56 codex - AI Watch saves progress when a worker stalls
