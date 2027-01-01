---
date: 2027-01-02
kind: fixed
prs: -
area: tools
title: AI Watch verifies the PR head before completing a task
---
Problem: A reused branch could make a managed run appear delivered by another PR.
Method: Track the PR and head, verify the merged task copy, and require current GitHub Actions QC before readiness and auto-merge.
Numbers: Audited 33 live board flags and archived five proven closeouts.
Fixed before: #763 - worker checkpoints did not identify the merged PR and exact head.
By: 2027-01-02 01:23 codex - AI Watch verifies the PR head before completing a task
