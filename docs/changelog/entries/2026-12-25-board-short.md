---
date: 2026-12-25
kind: improved
prs: -
area: tools
title: The handoff board is shorter: finished tasks are counted once, not listed one by one
---
Problem: every AI reads the board many times, and finished tasks filled it with one line each.
Method: the short board keeps only the count; `board --all` still lists each one.
Numbers: board output 10,074 characters before, 7,990 after (2026-12-25).
By: 2026-12-25 03:24 claude - The handoff board is shorter: finished tasks are counted once, not listed one by one
