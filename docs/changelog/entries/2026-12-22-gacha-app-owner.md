---
date: 2026-12-22
kind: improved
prs: -
area: gacha
title: Move gacha core, stock, sheet, and trial modules into apps/gacha
---
Problem: Gacha core, stock, Google Sheet, and trial logic lived in main_python/ instead of apps/gacha/.
Method: Moved gacha.py, gacha_sheet.py, gacha_stock.py, and gacha_trial.py into apps/gacha/ while keeping hub_api_gacha.py as a thin hub route binder and updating MICEHub.spec, docs/systems.json, and QC checks.
By: 2026-12-22 21:30 gemini - Move gacha core, stock, sheet, and trial modules into apps/gacha
