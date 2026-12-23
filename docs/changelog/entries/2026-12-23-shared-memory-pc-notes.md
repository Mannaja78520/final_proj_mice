---
date: 2026-12-23
kind: improved
prs: -
area: ai
title: All AIs read the same notes and hear when their rules are old
---
Problem: Only Claude could see the notes Claude had saved, and a checkout behind main gave old rules without a word.
Method: `tools/memory.py list` also shows the notes kept on this PC, `add --pc` keeps private facts out of git, and `tools/start_note.py` reports old rules in the start hook and in `handoff.py check` and `claim`.
By: 2026-12-23 18:42 claude - All AIs read the same notes and hear when their rules are old
