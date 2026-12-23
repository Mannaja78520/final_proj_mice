---
date: 2026-12-24
kind: new
prs: -
area: tools
title: Ask a stronger AI after a QC check fails twice
---
Problem: Direct chats did not get the same stuck-loop push as AI Watch when the same QC check kept failing.
Method: Added tools/stuck.py to track per-branch failures by code state in the worktree git dir and print a ready ai_advisor.py command once on the second failure after a code change (skipped in CI).
By: 2026-12-24 00:58 gemini - Ask a stronger AI after a QC check fails twice
