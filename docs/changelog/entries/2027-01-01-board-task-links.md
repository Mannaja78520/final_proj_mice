---
date: 2027-01-01
kind: improved
prs: -
area: agents
title: Board records what a task is part of, waits for, and who looks after it
---
Problem: the board did not say which task waits on which or what it was split from.
Method: `handoff.py link` and `new --part-of/--after`; `board --json` carries part_of, after and owner.
Late plan: the plan was written in the task file but committed together with the code, not before it.
By: 2027-01-01 19:10 claude - Board records what a task is part of, waits for, and who looks after it
