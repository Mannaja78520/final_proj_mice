---
date: 2026-12-03
kind: new
prs: -
area: tools
title: A free AI starts the next queued task by itself when its limit resets or it has nothing running
---
Problem: Codex's limit reset at 21:46 (2026-12-02) and it sat idle until the user asked why it had no work.
Method: each watchdog tick, an AI that is back or has nothing running claims the next task marked `Queue: auto` (python tools/handoff.py queue <name> simple|hard) and starts a fresh session on that task's tier; per-AI max_parallel cap (Gemini 4, others 3); old unqueued task files are never started.
Numbers: simulated limit reset with fakes: 0 human steps, 6 of 6 sabotages caught (check_auto_dispatch).
