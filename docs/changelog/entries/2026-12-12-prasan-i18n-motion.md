---
date: 2026-12-12
kind: new
prs: -
area: hub
title: Prasan: 4-language UI (th/en/zh/ja) and reduced-motion CSS
---
Problem: Prasan web UI was Thai-only and had no reduced-motion transitions.
Method: Added a 4-language selector (th/en/zh/ja) keeping chat messages in original text, and short CSS transitions with prefers-reduced-motion support.
Numbers: test_lang_assets_and_reduced_motion_css 1/0 (0.586s), node --check web/lang.js exit 0.
By: 2026-12-12 19:31 gemini - Prasan: 4-language UI (th/en/zh/ja) and reduced-motion CSS
