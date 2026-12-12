---
date: 2026-12-12
kind: improved
prs: -
area: installer
title: Rename tools/install_mice.py to tools/install_MICE.py
---
Problem: `tools/install_mice.py` still used lowercase `mice` after the Phase 2b uppercase `MICE` rename.
Method: Renamed `tools/install_mice.py` to `tools/install_MICE.py` via case-safe `git mv` and updated installer scripts, docs, systems registry, and installer/uninstall QC checks.
By: 2026-12-12 13:59 gemini - Rename tools/install_mice.py to tools/install_MICE.py
