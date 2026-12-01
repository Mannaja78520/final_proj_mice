---
date: 2026-12-01
kind: improved
prs: -
area: voice
title: Conversations answer sooner: hearing starts during the end-of-question pause, and the answer's voice is made as soon as the answer exists
---
Problem: each turn waited 1.5 s of quiet, then hearing (0.75 s median, 2.2 s p95 with all apps), then the page round trip before the voice was even asked.
Method: the words so far are heard after 0.5 s of quiet and thrown away if the visitor speaks again; /ask starts making the answer's sound with the same voice and cache key /say uses (config: conversation.earlyHearMs, tts.preSpeak).
Numbers: see docs/experiments/experiment-records.md (2026-12-01 round 2, measured on the PC).
