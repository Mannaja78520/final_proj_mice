---
date: 2026-12-25
kind: improved
prs: 700
area: agents
title: AI helpers look for real problems in every new task and say them before they start
---
Problem: AIs often stayed silent about a doubt, and the user took silence as "this can be done".
Method: the existing rule now says to look for what the user did not think of, what is unclear and what is wrong before every new task, and to say only what is real; nothing found means start. If the user is not convinced and the problem is still real, the AI argues again until the user agrees or says to do it. Friend repos and Prasan get the same rule.
The review of hard work follows the user's earlier decision too: another vendor reads it when one is free, and when none is, the strongest AI left does, in a fresh chat, as an expert who argues against it. AI Watch no longer leaves such a pull request waiting for days.
Late plan: the branch first only closed finished tasks; the rule was ordered on the way and its text and plan went into the same commit.
By: 2026-12-25 02:21 claude - AI helpers look for real problems in every new task and say them before they start
