---
date: 2026-12-02
kind: fixed
prs: -
area: qc
title: Camera names plugged into the PC no longer count as untranslated text in the language check
---
Problem: Plugging in a camera such as the Logitech BRIO made the language check fail: its device name on the camera page counted as English text left untranslated, so every PR failed QC on that PC.
Method: The camera page marks each device name as data (`data-user-text`), which the check already skips; no camera names are listed in the check.
