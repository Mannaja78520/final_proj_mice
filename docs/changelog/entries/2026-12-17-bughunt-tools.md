---
date: 2026-12-17
kind: fixed
prs: -
area: tooling
title: Handoff and dispatch tools: no lost commits on a failed claim push
---
Problem: a failed commit plus failed push in claim --push reset a real commit, and several commands crashed on missing files.
Method: check the commit result before any reset and guard the missing-file paths.
By: 2026-12-17 11:11 claude - Handoff and dispatch tools: no lost commits on a failed claim push
