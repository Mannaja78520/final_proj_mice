---
date: 2026-12-20
kind: fixed
prs: -
area: tools
title: Deploy test retries a guest session that times out
---
Problem: copying a file into the test PC failed once with a guest-session timeout and ended the whole run.
Method: the same retry used for a session that is still starting now also covers a session timeout.
By: 2026-12-20 18:29 claude - Deploy test retries a guest session that times out
