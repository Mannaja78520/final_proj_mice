---
date: 2026-12-10
kind: new
prs: -
area: tools
title: Publish split apps as private repos
---
Problem: split app trees had no way to become real repos from a PC.
Method: `tools/publish_split.py [--apply]` builds each tree, creates the private repo with `gh` and pushes; dry run by default. The generated repo QC no longer demands equal lang keys (keys differ per pack by design).
By: 2026-12-10 12:51 claude - Publish split apps as private repos
