---
date: 2026-12-22
kind: improved
prs: -
area: tools
title: AI Watch provider switches
---
Problem: AI Watch had one global switch, so reserving one provider for direct use stopped automatic project recovery.
Method: add shared local provider switches, enforce them at managed dispatch, resume, advisor, planning and ping entry points, and preserve or transfer running managed tasks.
By: 2026-12-22 10:10 codex - AI Watch provider switches
