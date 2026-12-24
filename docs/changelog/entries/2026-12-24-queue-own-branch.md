---
date: 2026-12-24
kind: fixed
prs: -
area: tools
title: A task queued from the main folder starts
---
Problem: a task written in the main folder says `Branch: main`. AI Watch refused it with SKIP_MAIN, so it waited in the queue for ever. A direct `send` could even start an AI in the main folder.
Method: `handoff.py queue` now gives a task that never started a branch name of its own. It refuses when that branch already exists. `send` never starts an AI in a folder that is on main.
Late plan: the first real queued task after the last fix found this; the fix was written at once and is reviewed before the merge.
By: 2026-12-24 20:09 claude - A task queued from the main folder starts
