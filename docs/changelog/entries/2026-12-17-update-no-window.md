---
date: 2026-12-17
kind: fixed
prs: -
area: hub
title: Update MICE runs without a command window
---
Problem: pressing Update MICE opened a cmd window on the screen.
Method: run the update hidden and write its output to MICE update.log; the no-window check now also refuses CREATE_NEW_CONSOLE.
By: 2026-12-17 10:53 claude - Update MICE runs without a command window
