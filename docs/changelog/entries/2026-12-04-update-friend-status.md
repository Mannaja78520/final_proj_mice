---
date: 2026-12-04
kind: fixed
prs: -
area: installer
title: Report failed updates and reopen MICE Hub after setup
---
Problem: Update stopped the Hub before checking if Git could download the update, and friend app pull failures were skipped.
Method: Check the download before stopping the Hub, reopen on setup failure, and report apps that could not update.
By: 2026-12-04 13:40 codex - Report failed updates and reopen MICE Hub after setup
