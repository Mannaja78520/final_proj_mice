---
date: 2026-12-15
kind: fixed
prs: -
area: hub
title: Remove Thai leaks in All-Jao Help (en/zh/ja) and pause Studio save_state poll when hidden
---
Problem: apps/all-jao/help/{en,zh,ja}.html contained 7 untranslated Thai UI labels (causing check_visual_language Thai-leak failures on PCs with All-Jao installed), and Studio save_state.js polled every 1s even when the browser tab was hidden.
Method: Translated all Thai UI button names in apps/all-jao/help/{en,zh,ja}.html, guarded save_state.js interval with document.hidden + visibilitychange refresh, and rebuilt web assets.
By: 2026-12-15 01:44 gemini - Remove Thai leaks in All-Jao Help (en/zh/ja) and pause Studio save_state poll when hidden
