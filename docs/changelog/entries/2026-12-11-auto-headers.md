---
date: 2026-12-11
kind: improved
prs: -
area: tools
title: The program writes task-file headers and the file table; short board
---
Problem: AIs rewrote generated lines in task files or added fields by hand, and other AIs misread them.
Method: `handoff.py sync` (also run by renew) writes header fields and file rows from git; a QC check refuses a bad header on changed task files; `board --brief` prints at most 5 lines.
By: 2026-12-11 00:58 claude - The program writes task-file headers and the file table; short board
