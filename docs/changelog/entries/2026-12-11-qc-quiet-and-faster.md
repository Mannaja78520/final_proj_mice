---
date: 2026-12-11
kind: fixed
prs: -
area: qc
title: Test runs open no browser tabs and skip a second firmware compile
---
Problem: Test runs left browser tabs open; the firmware was compiled twice in one run.
Method: One app started quietly opens nothing; test runs block and report any open; one shared firmware build cache.
Numbers: docs/experiments/experiment-records.md, 2026-12-11.
By: 2026-12-11 01:14 claude - Test runs open no browser tabs and skip a second firmware compile
