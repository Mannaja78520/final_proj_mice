---
date: 2026-12-25
kind: improved
prs: -
area: ai-watch
title: AI Watch checks that an AI's quota can hold a task before it sends the task
---
Problem: a queued task could start on an AI whose remaining quota was too small for one round.
Method: the tokens of past rounds, divided by the tokens per 1% of quota, give the percent a round needs.
By: 2026-12-25 02:25 claude - AI Watch checks that an AI's quota can hold a task before it sends the task
