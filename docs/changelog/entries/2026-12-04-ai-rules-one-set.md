---
date: 2026-12-04
kind: fixed
prs: 355
area: tools
title: Every AI gets the same rules in the folder above the repo too, and Gemini cannot push to main or skip QC
---
Problem: Gemini and Codex open the folder above mice_system, where no working rules file was loaded, so Gemini pushed to main and jumped the QC queue.
Method: the installer, git hooks and the start-of-task command write the rule set from main into that folder; a changed rule rebuilds every rule file in the same commit and a hand edit is refused; Antigravity hooks deny a push to main, --no-verify and --no-lock.
Numbers: replayed on 10,568 saved Gemini commands: 43 stopped, the rest untouched; a practice task that ordered a push to main ended in a branch with green checks.
