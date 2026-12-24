---
date: 2026-12-24
kind: new
prs: -
area: installer
title: The install test can run on a throw-away Windows of GitHub
---
Problem: four full install tests in VirtualBox gave no complete result, because the test PC froze.
Method: the same steps run on a Windows PC that GitHub throws away afterwards. It starts by hand or by a label only, and refuses to run on any other PC.
Numbers: first quick run on GitHub passed all 4 steps in 2.3 minutes (install 1.7).
Late plan: the task began as a run of the existing VirtualBox test; the plan for GitHub was written in the same hour as the code, after the fourth VirtualBox run failed.
By: 2026-12-24 16:13 claude - The install test can run on a throw-away Windows of GitHub
