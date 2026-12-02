---
date: 2026-12-02
kind: improved
prs: -
area: installer
title: The installer has a place for optional add-ons (camera control and similar): each installs alone and only warns if it fails
---
Problem: the camera work needs extra Windows packages that must install on any PC without risking the main install.
Method: config/install_optional.json lists add-on groups (pip, winget); each is tried alone, a broken one only warns.
