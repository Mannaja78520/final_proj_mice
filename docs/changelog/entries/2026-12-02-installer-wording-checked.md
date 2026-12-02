---
date: 2026-12-02
kind: improved
prs: -
area: installer
title: The install summary says 'already installed ✓ (checked)' for finished steps instead of 'skipped', which read as 'not done'
---
Problem: the NUC summary listed finished steps as "ข้าม" (skipped), which the user read as "not done".
Method: a step that found its work already done is shown as "มีอยู่แล้ว ✓ (ตรวจแล้ว)" / "already installed ✓ (checked)"; "not needed" and "could not be done" stay separate. Words come from config (haveKeys, warnKeys).
