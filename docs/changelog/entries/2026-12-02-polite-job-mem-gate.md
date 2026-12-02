---
date: 2026-12-02
kind: fixed
prs: -
area: qc
title: Hold new QC checks before hitting the Job Object memory cap
---
Problem: Parallel QC runs could hit the Windows Job Object hard memory limit (jobMemoryPct = 50%, 15.7 GB) and fail with MemoryError while machine-wide free RAM stayed above reserveRamGb.
Method: Added jobMemoryHoldPct (80%) in qc/data/qc_speed.json, job_current_memory_gb() in qc/lib/jobguard.py, and a job-memory hold gate in tools/polite.py Governor wired from qc/run_qc.py.
