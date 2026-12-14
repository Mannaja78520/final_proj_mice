---
date: 2026-12-14
kind: fixed
prs: -
area: agents
title: Keep Gemini dispatch permissions scoped
---
Problem: Gemini dispatch bypassed the CLI permission checks for every job.
Method: Use normal permissions and an optional session-scoped settings file.
By: 2026-12-14 11:45 codex - Keep Gemini dispatch permissions scoped
