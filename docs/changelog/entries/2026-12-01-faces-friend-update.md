---
date: 2026-12-01
kind: improved
prs: -
area: hub
title: Reconize's hub link is switched on when MICE starts it: hub cameras, a place in the GPU queue, faster face matching; the 'updated since tested' notice is cleared for the friend's new version
---
Problem: the friend's 2026-12-01 Reconize can use our camera sharing and GPU queue and can match several faces faster, but all three are off until someone sets them, so nothing used them; the Reconize screen also said "updated since tested" since September, and a new Reconize install has no admin/admin123 for our watcher to log in with.
Method: partners.json `env` is passed to Reconize when the hub starts it (a Windows variable of the same name wins); tested-with moved to their head 46e958b; the watcher reports which account it uses and, when the factory login is refused, says to make their robot-hub account.
Numbers: not measured on real hardware yet; fakes only (their own measurement with the hub's queue: look p95 665 -> 64 ms, docs/friend/friend_requests_to_send_2026-11-26.md).
