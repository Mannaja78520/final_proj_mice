---
date: 2026-12-13
kind: fixed
prs: -
area: gacha
title: Gacha: status messages, preset buttons and motion tests now follow your language, and dark themes stay readable
---
Problem: about 60 gacha status texts (saved, asking, machines answering, board done...) had no th/zh/ja entry; the preset notice buttons and the empty prize log were Thai only; motion test labels never translated; Hall, phase and tuning rows used fixed light colours that were unreadable in dark themes.
Method: added the texts and {} patterns to apps/gacha/lang (th/zh/ja, plus en/zh/ja for the Thai texts); motion.js translates its label with MICELang.say; the fixed colours now use themes.css tokens (--ok, --mut, --sunk, --line, --txt).
By: 2026-12-13 21:40 claude - Gacha: status messages, preset buttons and motion tests now follow your language, and dark themes stay readable
