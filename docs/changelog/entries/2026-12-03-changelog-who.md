---
date: 2026-12-03
kind: improved
prs: 354
area: tools
title: The change log says which AI did what and when, in order
---
Problem: No entry named who made the change or when; with several AIs on one change the order was only in git and the task files.
Method: One "By:" line per AI, oldest first, required from 2026-12-05 (`tools/changelog.py new --by`, then `by`); check_changelog refuses a missing, unknown or out-of-order name. Older entries are left as they are, not guessed.
By: 2026-12-03 23:20 claude - the field, the tool and the check
