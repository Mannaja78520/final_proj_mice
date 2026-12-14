---
date: 2026-12-14
kind: improved
prs: -
area: tools
title: Auto-merge rules now have a test that runs the real workflow script
---
Problem: the rules that decide which PR merges itself (label, who added it, draft, fork, base, quick-qc and full-qc green on the newest commit) were only checked as text, so a broken rule could merge a PR nobody meant to merge.
Method: check_auto_merge_rules takes the script out of .github/workflows/auto-merge.yml and runs it under node against a fake GitHub, through 24 cases of what may and may not merge. The workflow itself is unchanged.
Numbers: 73 checks pass; breaking the rules one at a time (13 edits) makes the check fail 12 times. The 13th, the sweep's own label filter, is also covered by the label re-check, so removing it alone changes nothing.
By: 2026-12-14 13:18 claude - Auto-merge rules now have a test that runs the real workflow script
