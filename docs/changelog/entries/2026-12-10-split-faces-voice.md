---
date: 2026-12-10
kind: improved
prs: -
area: tools
title: Faces and Voice can be split; repos carry app rules and protected-data guard
---
Problem: faces and voice could not leave the repo and split repos lacked the app's own rules and a guard for real user data.
Method: faces/voice run on the pinned core (their relative imports keep working), each repo gets docs/APP_RULES.md (the app header's rules and Do-not-change list), the protected-data rule, and a QC that refuses database, model, audio and key files. Both trees pass their own QC; voice serves alone from the new tree.
By: 2026-12-10 22:45 claude - Faces and Voice can be split; repos carry app rules and protected-data guard
