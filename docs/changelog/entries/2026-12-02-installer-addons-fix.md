---
date: 2026-12-02
kind: fixed
prs: -
area: installer
title: Fixed: the installer's add-on step crashed with an error on every real install (harmless, now reads its file)
---
Problem: the add-on step used a module it had not imported, so every real install printed an error line for it (the install still finished).
