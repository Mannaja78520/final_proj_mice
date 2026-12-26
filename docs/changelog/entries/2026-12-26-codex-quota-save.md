---
date: 2026-12-26
kind: improved
prs: -
area: tools
title: Codex jobs use less of the 5-hour quota
---
Problem: two Codex jobs emptied the 5-hour quota in about 75 minutes; many calls only asked whether a test had finished.
Method: Codex is told to wait for a long command in one call, shortens its conversation at 120000 tokens, and runs one heavy job at a time.
Numbers: before: 103 of 264 calls only waited. After: not measured yet.
By: 2026-12-26 16:30 claude - Codex jobs use less of the 5-hour quota
Late plan: the task file was written after the code; the change was asked in chat and started at once.
