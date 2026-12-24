---
date: 2026-12-24
kind: new
prs: -
area: tools
title: Changed AI rules and skills now reach every other repo by themselves
---
Problem: nothing sent changed rules or skills to the friend repos, Prasan and the split apps. The friend repos still had the text copied by hand on 10 December.
Method: `tools/share_rules.py` compares each of 13 repos with origin/main and opens one pull request per repo. The PC watchdog starts it once an hour. It waits until the rules were quiet for 2 hours, at most a day. A file edited in a repo is kept and named, and a closed pull request is not opened again. The list is `config/shared_rules.json`.
By: 2026-12-24 15:02 claude - Changed AI rules and skills now reach every other repo by themselves
