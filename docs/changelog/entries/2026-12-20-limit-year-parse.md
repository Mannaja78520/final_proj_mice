---
date: 2026-12-20
kind: fixed
prs: -
area: ai-watch
title: AI Watch reads a reset time that has a year
---
Problem: Codex wrote "try again at Dec 21st, 2026 1:36 AM"; the year 2026 was read as hour 20, so AI Watch held Codex until 20:00, 18 hours too long.
Method: the reset pattern in config/ai_watch.json now skips an optional year; a check covers the real wording.
By: 2026-12-20 23:46 claude - AI Watch reads a reset time that has a year
