---
date: 2026-12-01
kind: improved
prs: 298
area: voice
title: The robot starts saying an AI answer's first sentence while the AI is still writing the rest
---
Problem: an answer the AI writes was spoken only after the whole of it was written (PC with all apps: p95 7.0 s, 2026-11-27).
Method: the AI's words are read as they are written; the first whole sentence goes to the page once the same finishing steps leave it unchanged, and the page says it, then the rest. Same words; a verse is said whole.
Numbers: PC with all apps, first sound p50 2.58 -> 1.22 s, p95 4.82 -> 3.57 s (idle p50 2.10 -> 1.38 s); words with and without it 14/14 the same; cloud CPU first sentence up to 10.8 s before the whole answer. docs/experiments/experiment-records.md
