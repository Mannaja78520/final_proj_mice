---
date: 2026-12-11
kind: improved
prs: -
area: tooling
title: A Full access turn of the owner's desk app is not stopped by the AI guards
---
Problem: the user wants a Full access turn of their own desk app to be full, also in MICE; the Gemini guard and the git push guard stopped it.
Method: the app runs such a turn in a named Windows job; both guards check for that job and stand aside there only. Friends' repos, the QC lock and removing guards stay refused.
Numbers: real turns of Claude, Codex and Gemini: marked in Full access 3 of 3, not marked otherwise 3 of 3.
By: 2026-12-11 03:20 claude - guards stand aside for a Full access turn of the desk app
