---
date: 2026-12-03
kind: fixed
prs: -
area: install
title: Friend apps start after a restart; no repeating face measurement on a new PC
---
Problem: after a restart Reconize and All-Jao Games did not start ('npm'/'node' is not recognized); the face speed test crashed every 5 minutes.
Method: the installer's Node goes first on a friend's PATH; the face test waits until somebody is registered and the parts it needs exist.
