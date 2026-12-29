---
date: 2026-12-29
kind: fixed
prs: 759
area: faces
title: Keep private face alerts flowing without delaying signups
---
Problem: The alert relay could not read the FaceReg outbox, and a slow alert write could hold up Google signup processing.
Method: Give the relay its own outbox credential and keep alert writes independent of signup processing. Confirm the outbox is empty before disabling Sheet sync.
Fixed before: no
By: 2026-12-29 12:13 codex - Keep private face alerts flowing without delaying signups
