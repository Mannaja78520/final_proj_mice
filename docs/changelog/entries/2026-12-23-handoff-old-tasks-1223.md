---
date: 2026-12-23
kind: fixed
prs: 625
area: ai-watch
title: AI Watch no longer hands over old tasks, and the Claude advisor answers the question
---
Problem: when an AI hit its usage limit in a new worktree, 17 old tasks were handed to another AI; the Claude advisor sometimes answered about unpushed commits instead of the question.
Method: with no task named, only that AI's own tasks with a recent header time are handed over; a read-only question hands over nothing; the end-of-turn guard skips advisor sessions.
By: 2026-12-23 22:09 claude - AI Watch no longer hands over old tasks, and the Claude advisor answers the question
