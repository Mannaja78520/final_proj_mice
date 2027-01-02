---
date: 2027-01-02
kind: improved
prs: -
area: hub
title: Close 7 merged board tasks and record remaining lab/person checks
---
Problem: 7 merged tasks still had open task files on the board after `a9a905fd` closed the first 44.
Method: Verified PR merge states on GitHub, moved remaining lab/person/friend checks to `lab-day.md` and `leftover-verify-1223.md`, and closed all 7 with `handoff.py tidy --close`.
Numbers: 17 open -> 10 open (7 closed; 10 left open with real/ongoing software work).
By: 2027-01-02 13:17 gemini - Close 7 merged board tasks and record remaining lab/person checks
