---
date: 2026-12-13
kind: fixed
prs: -
area: camera
title: Cameras: the watch window now speaks your language, and four more camera messages are translated
---
Problem: apps/camera/watch.html loaded no language script, so its words stayed English in every language although apps/camera/lang already had them; 5 card texts (picture saved / not saved, cable-only tip, picture alt text) had no th/zh/ja entry.
Method: watch.html loads /MICE-lang.js (plain ES5, so old TV browsers still work); added the 5 texts to th/zh/ja and one Help sentence in 4 languages.
By: 2026-12-13 20:57 claude - Cameras: the watch window now speaks your language, and four more camera messages are translated
