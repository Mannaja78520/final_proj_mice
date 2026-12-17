---
date: 2026-12-17
kind: fixed
prs: -
area: hub
title: Hub: bus fix needs a login, safer robot upload and module checks
---
Problem: the RS485 bus check/fix routes answered without a login, /api/flash/at took any address text, and uploads to a module with a password failed.
Method: gate the two routes, validate the address, send uploads with the module login, and close leaked handles.
By: 2026-12-17 10:24 claude - Hub: bus fix needs a login, safer robot upload and module checks
