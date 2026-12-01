---
date: 2026-12-01
kind: fixed
prs: -
area: ai
title: On a PC with no graphics card the Voice no longer switches to a slower backup model, and a built-in GPU is used only when it measured faster
---
Problem: on a busy CPU-only PC the Voice gave up on the local AI after a fixed 20 s and asked a backup that took 105-340 s; on a PC with only a built-in Intel/AMD GPU the local AI silently ran on the CPU.
Method: the Voice learns how long each answering service takes on this PC and waits at least as long as the backup would take; a built-in GPU is measured once against the CPU in the background and the faster is used and written to the log.
Numbers: NUC test 2026-12-01, docs/experiments/experiment-records.md.
