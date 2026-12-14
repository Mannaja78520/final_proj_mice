---
date: 2026-12-13
kind: fixed
prs: -
area: gacha
title: Gacha: status messages, preset buttons and motion tests now follow your language, and dark themes stay readable
---
Problem: about 60 gacha status texts (saved, asking, machines answering, board done...) had no th/zh/ja entry; the preset notice buttons and the empty prize log were Thai only; motion test labels never translated; the machine buttons (Force Drop, Drain, Test, Tune) and the tuning panel were English only; Hall, phase and tuning rows and the machine test buttons used fixed light colours that were unreadable in dark themes.
Method: added the texts and {} patterns to apps/gacha/lang (th/zh/ja, plus en/zh/ja for the Thai texts); motion.js translates its label with MICELang.say; the machine buttons and tuning panel texts are in th/zh/ja too; the fixed colours now use themes.css tokens (--ok, --mut, --sunk, --line, --txt, --warn, --acc) and Force Drop uses the danger button.
By: 2026-12-13 21:40 claude - Gacha: status messages, preset buttons and motion tests now follow your language, and dark themes stay readable
