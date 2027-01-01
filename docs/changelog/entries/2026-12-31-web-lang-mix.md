---
date: 2026-12-31
kind: fixed
prs: -
area: web
title: Lab Test and Prize machines presets follow the selected language
---
Problem: with English selected, Lab Test run messages, result placeholder, and Prize machines quick-preset names still showed Thai.
Method: Lab Test run messages and Prize machines preset names go through MICELang.say; Lab Test #labOut changed from <pre> to <div role="log"> so MICE-lang.js translates its placeholder, and nameOf() uses MICELang.current(); missing en/ja/zh texts added.
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/lab-test/, /app/gacha/, /?hubTab=tools, /studio/, 390 and 1280 px, console errors 0, clicked Gacha preset button in en/zh/ja and verified zero Thai UI leftovers and no overflow
UI impact: unchanged - Thai source copy stays the same; this fix only adds en/ja/zh translations and routes existing Thai strings through MICELang
Cross-app reason: Both apps/gacha and apps/lab-test share the same language-following fix from the demo hub audit (no Thai leftovers when en/zh/ja is selected).
Fixed before: no
By: 2026-12-31 18:48 claude - Lab Test and Prize machines presets follow the selected language
