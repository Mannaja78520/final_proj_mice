---
date: 2026-12-01
kind: improved
prs: 298
area: voice
title: The robot starts saying an AI answer's first sentence while the AI is still writing the rest
---
Problem: an answer the AI writes was spoken only after the whole of it was written (PC with all apps: p95 7.0 s, 2026-11-27).
Method: the AI's words are read as they are written; the first whole sentence goes to the page once the same finishing steps leave it unchanged, and the page says it, then the rest. Same words; a verse is said whole.
Numbers: cloud CPU with the PC's model, answers of 2+ sentences: first sentence ready 0.4-10.8 s (median 4.5 s) before the whole answer; same words 28/28. PC numbers pending. docs/experiments/experiment-records.md
