---
date: 2026-12-13
kind: fixed
prs: -
area: hub
title: Hardware list cache no longer reports a refresh done before it saved to disk
---
Problem: The hardware list cache (`DeviceCache`) marked a background refresh as done before it wrote its disk copy, so a new process right after could find no file and query again; Full QC linux shard 3 failed `check_health_fast` on PR #443.
Method: Clear the busy flag only after the disk copy is written (also when the read fails), and write it to a temp file then rename so no reader sees half a file; `check_health_fast` gained a 40-round check for the race.
Numbers: Repro on a Linux cloud clone: 63 of 200 refreshes had no file yet before, 0 of 300 after (`docs/experiments/experiment-records.md`).
By: 2026-12-13 08:24 claude - Hardware list cache no longer reports a refresh done before it saved to disk
