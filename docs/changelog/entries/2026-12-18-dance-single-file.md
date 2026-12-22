---
date: 2026-12-18
kind: improved
prs: -
area: tooling
title: Dance export also writes each dance as one file
---
Problem: exported dances were chained files, and the robot stopped about 0.25 s at every file change.
Method: to_sequence also writes <prefix><cap>all_00.yaml with the whole dance in one file.
Numbers: worst frame gap 253-273 ms chained, 90-116 ms as one file; docs/experiments/experiment-records.md (2026-12-17).
By: 2026-12-18 00:32 claude - Dance export also writes each dance as one file
