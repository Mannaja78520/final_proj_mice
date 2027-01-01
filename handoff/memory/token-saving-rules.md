---
name: token-saving-rules
description: Token and usage rules that apply to Claude, GPT and Gemini alike
metadata:
  type: feedback
---

Full rules: HANDOFF.md section Save tokens. Short version: heartbeat one line, no polling, grep then line ranges (never whole BRIDGE, PLAN.html, app.js), exploratory experiments get a numeric budget plus stop rule (default 3 rounds; any real gain without a quality loss counts, the 2% limit is only for RL we train ourselves), QC with --quiet on touched checks and GitHub full QC before merge, one task per session, model and effort chosen by difficulty using the current tiers. The experiment stop rule does not justify abandoning a repair or delivery. Save total tokens to a verified result: diagnose a failed method, change approach or escalate rather than repeatedly guessing or ending early.

**Why:** on 2026-09-29 five parallel max-effort sessions burned a 5-hour window in minutes; every call re-reads the whole conversation.
**How to apply:** parallel sessions are fine when they save time but avoid two touching the same files; see [[gpt-overflow-rule]].
