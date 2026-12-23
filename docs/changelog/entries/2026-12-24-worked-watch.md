---
date: 2026-12-24
kind: improved
prs: -
area: tools
title: AI Watch writes down by itself what worked and what did not
---
Problem: the memory of what was tried only grew when an AI reported it itself, so jobs that went in circles left no trace.
Method: AI Watch adds one record when a job is merged (worked) or goes round in circles (failed), with files, commit and tokens. Usage limits, stalls, pauses and faults of the AI program write nothing.
By: 2026-12-24 05:17 claude - note() in tools/limitwatch/completion.py, add_units and start versions in tools/worked.py, check_worked
