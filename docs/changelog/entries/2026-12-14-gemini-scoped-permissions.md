---
date: 2026-12-14
kind: fixed
prs: -
area: agents
title: Keep Gemini dispatch permissions scoped
---
Problem: Gemini dispatch bypassed the CLI permission checks for every job, and agy exited 0 when a headless command was auto-denied while backoff/wait kept the worker lease.
Method: Use accept-edits mode with optional session-scoped MICE_GEMINI_SETTINGS, stream agy output and return exit 1 on auto-denied tool errors, and release the task lease when completion enters backoff or wait.
By: 2026-12-14 11:45 codex - Keep Gemini dispatch permissions scoped
