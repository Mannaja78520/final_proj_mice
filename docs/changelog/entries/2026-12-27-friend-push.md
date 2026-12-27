---
date: 2026-12-27
kind: fixed
prs: -
area: tools
title: AIs may push to the friend repos again
---
Problem: The guard refused (Codex) or asked about (Claude, Gemini) every push to a friend's repo, against the user's standing approval of 2026-12-04.
Method: A plain push passes for every AI. A push that rewrites or deletes a branch there, and a merge there, still ask the person.
Fixed before: no
By: 2026-12-27 18:07 claude - AIs may push to the friend repos again
