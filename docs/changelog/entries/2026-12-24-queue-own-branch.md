---
date: 2026-12-24
kind: fixed
prs: -
area: tools
title: A task queued from the main folder starts
---
Problem: a task written in the main folder says `Branch: main`. AI Watch refused it with SKIP_MAIN, so it waited in the queue for ever. A direct `send` could even start an AI in the main folder.
Method: `queue`, `split`, `yield` and a `send` that has to wait now give a task that never started a branch name of its own. They refuse when that branch already exists here or on GitHub, and when started work still says main (`yield` only warns). `send` never starts an AI in a folder that is on main, also when the branch named in the file does not exist. An empty Branch line counts as no name.
Late plan: the first real queued task after the last fix found this; the fix was written at once and is reviewed before the merge.
By: 2026-12-24 20:09 claude - A task queued from the main folder starts
