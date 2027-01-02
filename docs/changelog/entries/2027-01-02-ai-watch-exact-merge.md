---
date: 2027-01-02
kind: fixed
prs: -
area: tools
title: AI Watch verifies the PR head before completing a task
---
Problem: A reused branch could make a managed run appear delivered by another PR.
Method: Verify the worker's published head, require exact-head review and fresh merge opt-in, and close tasks only with a changed merge blob and no outstanding worktree edits.
Numbers: Audited 33 live board flags and verified exact merge evidence for five closeouts archived by PR #830.
Fixed before: no
By: 2027-01-02 01:23 codex - AI Watch verifies the PR head before completing a task
