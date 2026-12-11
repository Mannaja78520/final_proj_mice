---
date: 2026-12-11
kind: fixed
prs: -
area: tools
title: AI Watch keeps a sent task until it is done and takes over from an AI that hit its limit
---
Problem: Claude jobs never started (CLI not on PATH), a job that only answered and exited was never sent again, no AI was stopped before its limit.
Method: the watcher follows every sent task until Status: done, resends or hands over, and waits for a limit reset by itself.
By: 2026-12-11 14:27 claude - AI Watch keeps a sent task until it is done and takes over from an AI that hit its limit
