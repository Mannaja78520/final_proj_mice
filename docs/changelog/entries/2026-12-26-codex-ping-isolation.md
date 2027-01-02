---
date: 2026-12-26
kind: improved
prs: -
area: ai-watch
title: Reduce Codex availability ping context
---
Problem: Codex availability pings loaded project instructions and could run repository commands.
Method: Run Codex pings in a temporary empty folder with rules and user config ignored.
Numbers: Prior scratch-folder result and baseline finding are recorded in docs/experiments/experiment-records.md.
By: 2026-12-26 15:44 codex - Reduce Codex availability ping context
