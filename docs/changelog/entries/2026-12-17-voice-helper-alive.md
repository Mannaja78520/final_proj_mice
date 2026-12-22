---
date: 2026-12-17
kind: fixed
prs: -
area: voice
title: Voice no longer says the helper did not answer while it is running
---
Problem: the hub waited 0.8 s for a status page that reads the GPU and can take over 2 s, so a working helper was shown as off.
Method: the hub asks a new /alive that does no work; pressing Start also replaces a helper that stays silent past 60 s.
Numbers: false "not running" 3 of 149 checks before, 0 of 149 after (docs/experiments/experiment-records.md).
By: 2026-12-17 10:00 claude - Voice no longer says the helper did not answer while it is running
