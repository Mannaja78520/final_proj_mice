---
date: 2026-12-02
kind: new
prs: -
area: bench
title: Lab tests for OTA, RS485, ESP-NOW, gachapon, dance, TV and network drop start with one command
---
Problem: lab day needed hours of setup before each board test.
Method: `python tools/lab_noncam.py` runs a pre-flight that fixes or names what is missing, then Thai step prompts, then saves numbers to experiment-records.md; rehearsed with a fake lab.
Numbers: dry-run only, 7/7 tests pass against fakes (docs/experiments/experiment-records.md).
