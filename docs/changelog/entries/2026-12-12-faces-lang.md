---
date: 2026-12-12
kind: improved
prs: -
area: faces
title: Faces: verify 4-language UI with agent-browser and add en.json parity
---
Problem: apps/faces/lang only shipped th/zh/ja packs without en.json parity and lacked a live 4-language browser check.
Method: Added apps/faces/lang/en.json matching the existing source keys and verified all 4 languages (en/th/zh/ja) at 1280x800 and 390x844 using agent-browser.
Numbers: check_language+check_lang_shared 42/0 (6.8s); agent-browser 4-language desk/mobile no-overflow 4/4.
By: 2026-12-12 20:10 gemini - Faces: verify 4-language UI with agent-browser and add en.json parity
