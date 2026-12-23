---
date: 2026-12-24
kind: new
prs: -
area: tools
title: Every task has a token limit, and AI Watch acts on it
---
Problem: nobody saw what a task cost, a round that was stopped was not counted at all, and a task could go on without a limit.
Method: AI Watch adds up new, re-read and output tokens of every round. At the limit a nearly finished task goes on, a task that is moving is saved and waits in the queue, and a task where nothing changed gets another approach. After three stops a person is asked to split it. `python tools/ai_watch.py tokens` shows the table.
Numbers: start limits come from 8 measured tasks (0.35M to 1.8M units). From 3 finished tasks of the same size on, the limit follows the history.
By: 2026-12-24 00:40 claude - Every task has a token limit, and AI Watch acts on it
