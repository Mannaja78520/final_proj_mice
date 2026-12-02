---
date: 2026-12-02
kind: new
prs: -
area: install
title: The installer asks which add-ons to install, with the right ones ticked for your PC
---
Problem: the optional add-ons step installed or skipped silently, so nobody could choose, for example the camera extras for a BRIO.
Method: a short checklist (name and one-line purpose) with the add-ons that suit the PC pre-ticked; Enter accepts, numbers toggle, a/n select all/none, and after 30 s with nobody there the recommended ones go in. MICE_OPTIONAL=all|none|ids skips the question; the answer is remembered and --ask-optional asks again.
