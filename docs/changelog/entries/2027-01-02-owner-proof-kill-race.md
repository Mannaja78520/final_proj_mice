---
date: 2027-01-02
kind: fixed
prs: -
area: tools
title: Handle psutil.NoSuchProcess race when reaping child in check_owner_proof
---
Problem: check_owner_proof.py crashed intermittently on Linux CI with psutil.NoSuchProcess between pid_exists(child) and psutil.Process(child) after killing child.
Method: Add _kill_pid(psutil, pid) helper catching psutil.NoSuchProcess in qc/checks/check_owner_proof.py (written by local model Muse in 56s, verified by Gemini).
Fixed before: no
By: 2027-01-02 23:28 gemini - Handle psutil.NoSuchProcess race when reaping child in check_owner_proof
