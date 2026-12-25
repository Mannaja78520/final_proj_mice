---
date: 2026-12-26
kind: improved
prs: -
area: docs
title: Record of the local model chat summary trial
---
Problem: it was unknown whether a local model can shorten a long chat for an AI handoff, and what it costs the GPU.
Method: one trial with Qwen3.5-4B while the GPU was idle; nothing was wired into any app.
Numbers: about 56% fewer tokens, +4.4 GB VRAM, finished work reported as not started; see docs/experiments/experiment-records.md (2026-12-26).
By: 2026-12-26 04:31 claude - Record of the local model chat summary trial
