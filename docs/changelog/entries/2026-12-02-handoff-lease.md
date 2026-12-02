---
date: 2026-12-02
kind: new
prs: -
area: agents
title: AI task files get a lease, a resume check and a status board, so a returning AI never redoes finished work
---
Problem: an AI that hit its usage limit came back with stale memory and redid, then overwrote, work another AI had finished.
Method: task files get Owner, Conversation, Lease-until, Status and Last commit; `handoff.py check` (STOP / HANDS_OFF / NEWER_HEAD / CLAIM) runs first on every resume; `claim` takes an exclusive lock and pushes the Owner line; the status board in HANDOFF.md is generated from the task files and `ai_watch` logs LOST tasks.
