---
date: 2026-12-24
kind: fixed
prs: -
area: tools
title: AI Watch starts queued work that has no branch yet
---
Problem: a queued task whose branch did not exist yet failed every time with "not found locally or on origin", and nobody made the branch. Two old tasks waited for that on 24 December.
Method: AI Watch makes the branch from main, only for a queued task with no owner and no commit. A task that has commits but lost its branch is still reported, never restarted. A refused send or a failed first claim leaves no branch behind, and a queued task without a branch can be paused.
Late plan: the fault was found while two tasks were being queued; the plan was written after the fix and reviewed before the merge.
By: 2026-12-24 15:47 claude - AI Watch starts queued work that has no branch yet
