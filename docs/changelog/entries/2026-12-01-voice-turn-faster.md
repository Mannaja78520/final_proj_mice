---
date: 2026-12-01
kind: improved
prs: 297
area: voice
title: Conversations answer sooner: hearing starts in the end-of-question pause, the answer's voice starts at once, and a Thai voice that stops answering is stood in for in seconds
---
Problem: each turn waited 1.5 s of quiet, then hearing; and the shipped Thai voice (Premwadee) failed 7 of 8 times at Microsoft, so every Thai line waited 10 s and then the flat Windows voice spoke.
Method: hear the words so far after 0.5 s of quiet (thrown away if the visitor speaks again); start the answer's sound with the answer; the language's backup voice joins after 3 s and stands in for 5 minutes.
Numbers: PC with all apps, wait after the last word p50 2.13 -> 1.50 s, p95 2.88 -> 1.86 s, same words 20/20; Thai line 10.0 s (no sound) -> 1.7-2.4 s (first 5.6 s). docs/experiments/experiment-records.md
