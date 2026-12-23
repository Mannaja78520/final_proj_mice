---
date: 2026-12-23
kind: fixed
prs: -
area: ai
title: A merged task no longer keeps an AI from taking the next task
---
Problem: AI Watch counted the live lease of a task whose PR was already merged as running work, so the next task waited for nothing.
Method: the capacity count now asks the same "is it done or merged" question as the board.
By: 2026-12-23 22:32 claude - A merged task no longer keeps an AI from taking the next task
