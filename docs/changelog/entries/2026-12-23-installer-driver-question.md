---
date: 2026-12-23
kind: fixed
prs: -
area: install
title: The installer no longer waits forever at the virtual camera question: after 30 seconds without an answer it skips only that driver and goes on
---
Problem: an install nobody watched stood still at the driver's y/N question.
Method: the question has a time limit; no answer counts as no, never as yes, and the driver is offered again next time.
Numbers: the full test PC run of 2026-12-23 waited about 40 minutes at this question; now at most 30 seconds.
By: 2026-12-23 23:35 claude - The installer no longer waits forever at the virtual camera question: after 30 seconds without an answer it skips only that driver and goes on
