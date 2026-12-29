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
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: Faces Help rollback in EN/TH/JA/ZH at 390 and 1280 px in the Hub Help renderer, console errors 0, no horizontal overflow. Opened the rollback section and verified the empty-outbox step appears before disabling sync.
By: 2026-12-29 12:13 codex - Keep private face alerts flowing without delaying signups
