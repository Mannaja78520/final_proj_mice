---
date: 2026-12-25
kind: improved
prs: -
area: agents
title: AI helpers name at least one real downside before they start a new task
---
Problem: AIs often stayed silent about a doubt, and the user took silence as "this can be done".
Method: the existing rule now says to name at least one real downside before every new task, unasked, then start. If the user is not convinced, the AI argues again with a new reason until the user agrees or says to do it anyway. Friend repos and Prasan get the same rule.
Late plan: the branch first only closed finished tasks; the rule was ordered on the way and its text and plan went into the same commit.
By: 2026-12-25 02:21 claude - AI helpers name at least one real downside before they start a new task
