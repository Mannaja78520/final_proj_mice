---
date: 2026-12-05
kind: fixed
prs: -
area: installer
title: Report a stalled Windows uninstaller instead of waiting indefinitely
---
Problem: A Windows tool uninstaller could hold MICE open indefinitely.
Method: Wait up to three minutes for the tool launcher and report unfinished removal.
Numbers: The prior quick VM run hit its 120-minute uninstall deadline. Windows regression QC: 32 passed; sabotage: 1 caught.
By: 2026-12-05 04:54 codex - Report a stalled Windows uninstaller instead of waiting indefinitely
