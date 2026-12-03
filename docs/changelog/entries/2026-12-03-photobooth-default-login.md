---
date: 2026-12-03
kind: improved
prs: -
area: installer
title: Photobooth starts with admin / admin123
---
Problem: Photobooth's installer made a random admin password; the user wanted admin / admin123 out of the box.
Method: Photobooth `admin-set-password --factory-default` (friend repo, pushed with the user's permission) and install-main.ps1 uses it; our installer no longer pipes a password.
