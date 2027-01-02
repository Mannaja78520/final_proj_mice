---
date: 2027-01-03
kind: new
prs: -
area: hub
title: Add browser QC test for All-Jao Games start failure, ready frame, and popup block
---
Problem: All-Jao Games page (apps/all-jao/index.html) had zero browser QC tests covering start failure, ready iframe, or blocked popup handling.
Method: Add qc/checks/check_all_jao_page.py (written by local model Muse in 1 round: 295s generation + 233s judge_break.py red on 3/3 intentional breaks; reviewed by Gemini, added fake_serial.reset()).
By: 2027-01-03 00:11 gemini - Add browser QC test for All-Jao Games start failure, ready frame, and popup block
