---
date: 2026-12-14
kind: fixed
prs: -
area: qc
title: Mock agy executable in check_ai_dispatch for Linux CI
---
Problem: check_ai_dispatch.py crashed on Linux CI when gemini_dispatch invoked agy via subprocess.Popen without an agy binary on PATH.
Method: Add a temp PATH stub for agy and mock subprocess.Popen alongside subprocess.run in qc/checks/check_ai_dispatch.py.
By: 2026-12-14 14:42 gemini - Mock agy executable in check_ai_dispatch for Linux CI
