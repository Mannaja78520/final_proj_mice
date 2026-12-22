---
date: 2026-12-22
kind: new
prs: -
area: agents
title: Each AI finds newer models and uses them after a test
---
Problem: model ids were fixed in config; the Claude CLI aliases still gave 5.5 while 5.6 was available.
Method: tools/check_models.py --update asks every AI that is ON, takes a newer id only after a small task passes, keeps the config id as fallback.
By: 2026-12-22 12:04 claude - Each AI finds newer models and uses them after a test
