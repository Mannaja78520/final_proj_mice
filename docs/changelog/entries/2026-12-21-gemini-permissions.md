---
date: 2026-12-21
kind: improved
prs: -
area: ai
title: Allow authorized headless Gemini permission bypass
---
Problem: Managed Gemini jobs could stall when agy denied headless tools.
Method: Added an explicit wrapper flag and enabled it for managed dispatch and watcher jobs; default direct calls remain guarded.
By: 2026-12-21 02:37 codex - Allow authorized headless Gemini permission bypass
