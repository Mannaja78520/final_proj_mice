---
date: 2026-12-01
kind: improved
prs: 296
area: voice
title: Voice finds the saved answer about 7 times faster, with exactly the same answers
---
Problem: matching a heard question to the 362 saved questions took 21 ms p50 / 35 ms p95 of pure Python inside the Voice process.
Method: remember each saved question's prepared form, keep one indexed matcher per question, skip the full score only when its upper bound cannot win.
Numbers: 2.8 ms p50 / 7.6 ms p95; 2147 test inputs give the same score and the same answer as before.
