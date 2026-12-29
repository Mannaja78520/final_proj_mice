---
date: 2026-12-29
kind: fixed
prs: -
area: hub
title: Opening an app from Main waits on the same page with a friendly loader, no more white tab
---
Problem: Pressing Open on Photobooth, Photobooth APOE, Reconize or All-Jao opened an empty white tab at once and filled it only after the app had started; a reload did not help. Opening an app right after stopping it from the Stop list failed at once with "stopped on its own".
Method: New shared `MICE.Wait` (shared/web/MICE-ui.js): the pressed page shows the app name, three hopping dots and the time waited, keeps the same wait on a second press, shows Try again and back to the hub after 30 s or on failure, and opens the tab only when the app answers (one Open now button when the browser blocks a late tab). Used by `MICE.Partner.open`, the photo booth admin and guest screens, and All-Jao. `partner_launch.forget` drops the record of apps the Stop list ended.
Numbers: before, live Main 2026-12-29: white tab for 16.1 s (and once about 150 s) before Photobooth APOE appeared; open after Stop failed in 0.6 s. After: Main shows the wait the whole time and the tab opened at the app after 18.5 s; open after Stop is a regression check in check_stop_chooser.
Fixed before: no
By: 2026-12-29 21:41 claude - Opening an app from Main waits on the same page with a friendly loader, no more white tab

Web skills: webapp-design, impeccable, animate, review-animations, break-ui, fix-layout-shift (the clicks ran in Playwright scripts, because agent-browser cannot swap this branch's MICE-ui.js into live Main)
Web proof: /app/photobooth-apoe/, /app/all-jao/, 360, 390, 768, 1280 and 1440 px, console errors 0, clicked Open booth screen twice, Try again, Open now, back to Hub link by keyboard, Thai, reduced motion, guest view
