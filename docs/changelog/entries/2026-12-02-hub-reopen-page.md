---
date: 2026-12-02
kind: improved
prs: -
area: hub
title: Clicking MICE Hub while already running opens the Hub web page
---
Problem: Clicking the MICE Hub desktop shortcut while the supervisor was already running exited silently without opening the browser, so users who closed the tab could not reopen the Hub from the shortcut.
Method: Updated main_python/supervisor.py --open-page to open http://127.0.0.1:<hubPort>/ when another supervisor already holds the lock, and verified in qc/checks/check_supervisor.py.
