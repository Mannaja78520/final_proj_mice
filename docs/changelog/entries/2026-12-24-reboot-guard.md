---
date: 2026-12-24
kind: new
prs: -
area: tools
title: AI can no longer restart or switch off a real machine
---
Problem: An AI session could run shutdown or reboot on the PC, a robot or the NUC by itself.
Method: tools/gemini_guard.py denies those commands for Gemini and, through a PreToolUse hook, for Claude in the repo. Not covered: Codex, chats opened outside the repo, reboots made from inside a script.
By: 2026-12-24 14:29 claude - AI can no longer restart or switch off a real machine
