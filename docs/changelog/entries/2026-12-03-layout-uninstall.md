---
date: 2026-12-03
kind: fixed
prs: -
area: tools
title: uninstall.ps1 is listed in the repo-root map so the root-tidy QC check passes again
---
Problem: main failed "every root entry is in config/layout.json" (uninstall.ps1 was added at the repo root without a layout line), so every batch land failed on its own.
Method: one line in config/layout.json.
