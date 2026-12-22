---
date: 2026-12-15
kind: fixed
prs: -
area: qc
title: Isolate fake child processes in check_voice_helper from global children.CHILDREN
---
Problem: qc/checks/check_voice_helper.py:_check_expired_start registered fake Process objects (with no pid) into global main_python.children.CHILDREN, causing background-thread errors during later cleanup in shared QC workers.
Method: Swapped children.CHILDREN with an isolated Children() instance inside a try/finally block in _check_expired_start and asserted no fake process leaks into the global registry.
By: 2026-12-15 01:48 gemini - Isolate fake child processes in check_voice_helper from global children.CHILDREN
