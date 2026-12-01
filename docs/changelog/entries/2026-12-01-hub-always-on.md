---
date: 2026-12-01
kind: new
prs: -
area: hub
title: The hub keeps itself running for days: it restarts after a crash or hang, caps its log and clears old logs when the disk is nearly full
---
Problem: a venue PC that runs for days had nothing to bring the hub back after a crash or hang, and logs could fill the disk.
Method: main_python/supervisor.py starts the hub and restarts it when it exits, stops answering or grows past a memory limit (growing wait, reset after a stable run), restarts once a night, rotates the log (5 MB x 8) and removes old logs and temp files when the disk is low. Never touches projects, sequences or databases.
