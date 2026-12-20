---
date: 2026-12-20
kind: fixed
prs: -
area: installer
title: Installer accepts a single extra option in MICE_ARGS
---
Problem: install.ps1 passed a single option in MICE_ARGS (for example --no-signin) to install_MICE.py letter by letter, so the install stopped with a usage error.
Method: the list of options is always built as an array, even with one item.
By: 2026-12-20 12:15 claude - Installer accepts a single extra option in MICE_ARGS
