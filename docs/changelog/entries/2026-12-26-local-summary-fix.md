---
date: 2026-12-26
kind: improved
prs: -
area: experiments
title: Record the local chat summary retry: methods and bigger models
---
Problem: the local summary of a long chat listed finished work as not started.
Method: fixed DONE/OPEN headings, a second merge pass and bigger local models on CPU; docs only, nothing wired in.
Numbers: Qwen3.5-9B two-pass 10/10 facts, 0 stale lines, 1,573 s on CPU; see docs/experiments/experiment-records.md.
By: 2026-12-26 16:22 claude - Record the local chat summary retry: methods and bigger models
