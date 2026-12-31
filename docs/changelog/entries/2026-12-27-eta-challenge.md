---
date: 2026-12-27
kind: improved
prs: -
area: ai
title: A missed finish time is challenged by another AI
---
Problem: A finish time was only a clock time, often a two hour range. Nobody saw what was left or why, and nothing happened when the time passed.
Method: `handoff.py eta` needs what is left, why, and one tight time (30 minutes at most). When it passes, AI Watch sends the three to another AI, once for each missed time, and the owner sees the answer on the next command.
By: 2026-12-27 15:15 claude - A missed finish time is challenged by another AI
