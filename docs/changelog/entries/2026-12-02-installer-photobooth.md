---
date: 2026-12-02
kind: new
prs: -
area: tools
title: Add Photobooth to one-command installer and fix optional_packages registry import
---
Problem: Photobooth was missing from the one-command installer's friendApps list, and optional_packages crashed with NameError: registry on fresh installs.
Method: Added Photobooth to config/install.json (clones Dummy/app with full tags, copies Node 24, runs install-main.ps1 -Release with a generated stdin password, registers Main/app) and imported registry in tools/installer/steps.py.
