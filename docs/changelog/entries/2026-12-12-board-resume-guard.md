---
date: 2026-12-12
kind: fixed
prs: -
area: ai-watch
title: Prevent obsolete AI Watch session resumes
---
Problem: Old session jobs could restart duplicate work without consulting the task board.
Method: Skip legacy session resumes when the lease-aware dispatcher is active.

By: 2026-12-12 22:24 codex - Prevent obsolete AI Watch session resumes
