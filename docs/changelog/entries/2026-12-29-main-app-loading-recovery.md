---
date: 2026-12-29
kind: fixed
prs: -
area: hub
title: Opening an app from Main waits on the same page with a friendly loader, no more white tab
---
Problem: Pressing Open on Photobooth, Photobooth APOE, Reconize or All-Jao opened an empty white tab at once and filled it only after the app had started; a reload did not help. Opening an app right after stopping it from the Stop list failed at once with "stopped on its own".
Method: New shared `MICE.Wait` (shared/web/MICE-ui.js): the pressed page shows the app name, three hopping dots and the time waited, keeps the same wait on a second press, shows Try again and back to the hub after 30 s or on failure, and opens the tab only when the app answers (one Open now button when the browser blocks a late tab; when pop-ups stay blocked after that press, the wait says how to allow them and keeps Open now and the way back). Used by `MICE.Partner.open`, the photo booth admin and guest screens, and All-Jao. `partner_launch.forget` drops the record of apps the Stop list ended; a part still running after Stop keeps its record, so the next Open cannot start a second copy, and a Stop during a start ends that start instead of the waiting page starting the app again. The tab opens straight at the app address, never at an empty page, and a late answer of an older press opens nothing. The language switch (shared/web/MICE-lang.js) now writes a status text only when it really changes: a `{}` entry that gives back the same English text made the page translate itself forever until the tab crashed (proven 2026-12-29: same en.json, old MICE-lang.js crashed on the first Open, the new one does not).
Numbers: before, live Main 2026-12-29: white tab for 16.1 s (and once about 150 s) before Photobooth APOE appeared; open after Stop failed in 0.6 s. After: Main shows the wait the whole time and the tab opened at the app after 18.5 s; open after Stop is a regression check in check_stop_chooser.
Fixed before: no
By: 2026-12-29 21:41 claude - Opening an app from Main waits on the same page with a friendly loader, no more white tab

Web skills: webapp-design, impeccable, animate, review-animations, break-ui, fix-layout-shift, agent-browser
Web proof: /app/photobooth-apoe/, /app/all-jao/, 360, 390, 768, 1280 and 1440 px, console errors 0, clicked Open booth screen twice, Try again, Open now, back to Hub link by keyboard, Thai, reduced motion, guest view; clicks ran in Playwright scripts with this branch's MICE-ui.js swapped into live Main; layout shift after the click 0 at 390 and 1440 px on Slow 4G; agent-browser on /app/photobooth-apoe/ (branch files, mocked start): two presses gave one wait and one tab, the tab opened at the app when ready, a failed start showed Try again and back to Hub, no sideways scroll at 360 and 390 px, console errors 0
