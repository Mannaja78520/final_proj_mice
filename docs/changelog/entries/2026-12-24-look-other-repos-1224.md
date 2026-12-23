---
date: 2026-12-24
kind: improved
prs: -
area: qc
title: AIs must look at real pictures in Prasan and friend apps too
---
Problem: only MICE asked an AI to look at the page it changed. In Prasan and the friends' apps nothing asked for it.
Method: `tools/web_look.py --repo <folder>` takes the pictures of another running app and lets another AI, or a fresh chat when no other one is free, look at them. Prasan keeps the record and its own test checks it; for a friend's repo the record stays on this PC.
Numbers: first use on Prasan: 4 pictures, 8 findings from a fresh Claude chat (Gemini and Codex gave no usable look). `check_web_look` 64 checks.
Late plan: the work began as one small option for `web_look.py`; it grew past the small size when the record for Prasan and the tests were added, and the plan was written then.
By: 2026-12-24 04:55 claude - AIs must look at real pictures in Prasan and friend apps too
