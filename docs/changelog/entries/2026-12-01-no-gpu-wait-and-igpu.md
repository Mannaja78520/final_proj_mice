---
date: 2026-12-01
kind: fixed
prs: -
area: ai
title: PCs with no graphics card (e.g. a NUC) answer faster: no switch to a slower backup, face recognition gives the Voice the CPU first, built-in GPU used only when measured faster
---
Problem: on a busy CPU-only PC the Voice gave up on the local AI after a fixed 20 s and asked a backup that took 105-340 s; on a PC with only a built-in Intel/AMD GPU the local AI silently ran on the CPU.
Method: the Voice learns how long each answering service takes on this PC and waits at least as long as the backup would take; a built-in GPU is measured once against the CPU in the background and the faster is used and written to the log; the hub starts face recognition at below-normal priority, and the backup model is not kept in memory when it would only run on the CPU.
Numbers: NUC test 2026-12-01, docs/experiments/experiment-records.md.
