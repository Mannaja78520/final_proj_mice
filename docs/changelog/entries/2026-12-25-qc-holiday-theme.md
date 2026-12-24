---
date: 2026-12-25
kind: fixed
prs: -
area: qc
title: The New Year theme no longer makes the web tests fail
---
Problem: from 25 December the Hub's New Year theme replaced the theme a web test had saved, so 8 of its 17 colour checks failed on every branch with no code change.
Method: the throwaway Hub that tests start has the seasonal schedule off. The colour limits and the theme itself are unchanged, and the check now proves it with the date 25 December passed in.
Late plan: found while another change was being tested; the four-line fix was written to prove the cause, and the plan went in with it before the review.
By: 2026-12-25 01:10 claude - The New Year theme no longer makes the web tests fail
