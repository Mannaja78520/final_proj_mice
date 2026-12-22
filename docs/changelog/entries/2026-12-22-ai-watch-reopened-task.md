---
date: 2026-12-22
kind: fixed
prs: -
area: ai
title: Resume newly queued work after historical branch merges
---
Problem: A branch name merged earlier made a newly queued project look delivered, so AI Watch incorrectly stopped.
Method: Compare task and managed-run timestamps with actual historical merge evidence, as the live board does, and claim a newer explicitly released queue copy only when the target file is clean.
By: 2026-12-22 00:21 codex - Resume newly queued work after historical branch merges
