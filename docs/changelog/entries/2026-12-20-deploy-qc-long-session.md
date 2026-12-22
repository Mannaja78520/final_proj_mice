---
date: 2026-12-20
kind: fixed
prs: -
area: tools
title: Deploy test gives the first guest session minutes, not seconds
---
Problem: VBoxManage was killed after 60-90 seconds while opening the first guest session, which left a half-open session and made every later call answer 'starting'.
Method: every guest call now gets at least 180 seconds, the desktop wait 240.
By: 2026-12-20 19:31 claude - Deploy test gives the first guest session minutes, not seconds
