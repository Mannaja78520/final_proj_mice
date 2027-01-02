---
date: 2027-01-02
kind: fixed
prs: -
area: tools
title: AI Watch verifies the PR head before completing a task
---
Problem: A reused branch could make a managed run appear delivered by another PR.
Method: Verify the worker's published and checkout head, review exact-head immutable snapshots, require fresh merge opt-in without unconditional branch deletion, and close tasks only with a changed merge blob and clean staged/unstaged status across all checkouts.
Numbers: Audited 33 live board flags and verified exact merge evidence for five closeouts archived by PR #830.
Fixed before: no
By: 2027-01-02 01:23 codex - AI Watch verifies the PR head before completing a task
