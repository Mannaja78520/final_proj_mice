---
date: 2026-12-23
kind: new
prs: -
area: tools
title: Verify named web skills were actually opened in local chat logs
---
Problem: `check_web_skills.py` only checked that `Web skills:` named skills, not whether a chat of the branch really opened them.
Method: Added `tools/skill_use.py` to scan local Claude and Codex JSONL logs (tool names and paths only, since branch start) and wired it into `check_web_skills.py`, skipping GitHub Actions, Gemini, and no-log cases as unprovable.
Numbers: Real local log scan for this branch took 0.758 s (budget 5 s).
By: 2026-12-23 23:45 gemini - Verify named web skills were actually opened in local chat logs
