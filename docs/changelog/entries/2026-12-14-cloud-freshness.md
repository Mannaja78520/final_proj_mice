---
date: 2026-12-14
kind: improved
prs: -
area: agents
title: Check cloud changes before resuming work
---
Problem: Cloud work can advance while a local checkout contains uncommitted work.
Method: Check the board, lease and relevant remote refs before work and handoff, preserving local changes.
By: 2026-12-14 11:45 codex - Check cloud changes before resuming work
