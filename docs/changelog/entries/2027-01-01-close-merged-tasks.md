---
date: 2027-01-01
kind: fixed
prs: -
area: tools
title: 22 finished tasks closed on the board
---
Problem: tasks whose PR had merged still showed as open on the board.
Method: checked each file, then `handoff.py tidy --close`; one line each stays in docs/archive/tasks_done.md.
Fixed before: (write 'no', or '#<PR>, #<PR> - <what still went wrong>')
By: 2027-01-01 13:48 claude - 22 finished tasks closed on the board
