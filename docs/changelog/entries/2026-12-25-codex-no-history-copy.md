---
date: 2026-12-25
kind: improved
prs: -
area: tools
title: Codex helpers get a short task brief, not a copy of the whole chat
---
Problem: Codex copied the whole chat to 9 of 10 helpers on 2026-12-20; the rule was one clause inside a model list.
Method: A rule of its own at the top of the Codex section: fork_turns="none" and a brief with goal, files, must-not, done-when.
Numbers: Before: helper start about 118k tokens copied, 22k fresh. After: not measured until Codex is back (2026-12-27).
By: 2026-12-25 06:54 claude - Codex helpers get a short task brief, not a copy of the whole chat
Late plan: the request is one rule line, and I wrote the line before I saw that a rules file needs a written and reviewed plan first.
