---
date: 2026-12-24
kind: new
prs: -
area: tools
title: AI Watch makes one small improvement a day by itself
---
Problem: when no work was waiting, the AIs' unused quota did nothing, and ways that kept failing stayed as they were.
Method: once a day, only when an AI has quota to spare and no full-screen program runs, AI Watch starts one small job from fresh evidence (a way that failed twice, or a check a merged PR says was not run). One fixed AI, a limit of 600,000 units and 40 minutes a round; over it the work is saved and nobody is asked. Off switch: `idle_improve.enabled` in `config/ai_watch.json`.
By: 2026-12-24 06:10 claude - AI Watch makes one small improvement a day by itself
