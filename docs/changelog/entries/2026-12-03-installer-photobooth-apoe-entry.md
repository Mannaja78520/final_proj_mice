---
date: 2026-12-03
kind: new
prs: -
area: tools
title: Installer can set up Photobooth APOE from its own repository
---
Problem: Photobooth APOE (Kittifirst) had no entry in the one-command installer.
Method: Added it to `friendApps` in `config/install.json` (commit 00b7db16, pushed straight to main; entry added afterwards). PR #353 later pins its revision.
