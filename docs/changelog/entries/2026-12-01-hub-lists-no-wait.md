---
date: 2026-12-01
kind: improved
prs: 296
area: hub
title: Hub pages no longer freeze for seconds while boards, cables and webcams are re-scanned
---
Problem: every page poll after a list's shelf life (boards 10 s, cables 8 s, webcams 60 s) waited the whole re-scan; starting a show read the same list.
Method: show the last list at once and re-scan once in the background; other PCs' hubs are asked together, not one by one.
Numbers: hub alone, polls every 0.5 s for 45 s: /api/modules p95 7296 -> 7 ms, /api/cameras p95 7265 -> 4.5 ms, p50 58 -> 2.3 ms. Tested against fakes, not real boards.
