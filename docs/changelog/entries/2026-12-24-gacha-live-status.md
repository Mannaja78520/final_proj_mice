---
date: 2026-12-24
kind: improved
prs: -
area: gacha
title: Prize machines page shows each machine live
---
Problem: the machine table did not refresh by itself and did not show magnets passed or which board answered.
Method: poll the board status every 2 seconds and repaint only the live cells.
By: 2026-12-24 15:38 claude - Prize machines page shows each machine live

Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: gacha Machines table and help pages (th, en, ja, zh), 390 and 1280 px, console errors 0, opened the Machines tab and watched the live column refresh
