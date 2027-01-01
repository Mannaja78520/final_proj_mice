---
date: 2026-12-29
kind: fixed
prs: -
area: hub
title: Opening an app from Main waits on the same page with a friendly loader, no more white tab
---
Problem: Pressing Open on Photobooth, Photobooth APOE, Reconize or All-Jao opened an empty white tab at once and filled it only after the app had started; a reload did not help. Opening an app right after stopping it from the Stop list failed at once with "stopped on its own".
Method: The shared `MICE.Wait` shows the app, the time waited and how many launch parts are ready when the Hub reports them. A second press keeps the same wait. After 30 s (10 s for All-Jao) or on failure, the wait offers Try again and Back. The app opens once it answers, with an Open now button if the browser blocks the tab. Stop blocks starts for the selected apps throughout both sweeps and cleanup, keeps any surviving process records, and invalidates pending launch IDs. The Hub expires IDs after 180 s and caps their number. Retry, Back and leaving the page discard earlier results. All-Jao visitors and staff use the same recovery controls and always play through the Hub so wins can award prizes. If its play route times out, the page offers retry. The language switch now writes status text only when it changes. In the 2026-12-29 test, rewriting identical English text caused the tab to crash. The light-strip page check in check_board_frame now waits for the page head to mount before reading it (it failed 4 of 10 runs on this branch, 0 of 6 after).
Numbers: before, live Main 2026-12-29: white tab for 16.1 s (and once about 150 s) before Photobooth APOE appeared; open after Stop failed in 0.6 s. After: Main shows the wait the whole time and the tab opened at the app after 18.5 s; open after Stop is a regression check in check_stop_chooser; the waits, Open now, Try again and All-Jao are a browser regression check in check_wait_open (20 cases on the real page, 7 fail with the old page files).
Fixed before: no
By: 2026-12-29 21:41 claude - Opening an app from Main waits on the same page with a friendly loader, no more white tab

Web skills: webapp-design, impeccable, animate, review-animations, break-ui, fix-layout-shift, agent-browser
Web proof: /app/photobooth-apoe/, /app/all-jao/, 360, 390, 768, 1280 and 1440 px, console errors 0, clicked Open booth screen twice, Try again, Open now, back to Hub link by keyboard, Thai, reduced motion, guest view; clicks ran in Playwright scripts with this branch's MICE-ui.js swapped into live Main; layout shift after the click 0 at 390 and 1440 px on Slow 4G; agent-browser on /app/photobooth-apoe/ (branch files, mocked start): two presses gave one wait and one tab, the tab opened at the app when ready, a failed start showed Try again and back to Hub, no sideways scroll at 360 and 390 px, console errors 0
Web proof: 2027-01-02, fake Hub and camera, 12 screenshots at 390 and 1280 px cover the APOE and All-Jao loading states and All-Jao Help in en, th, ja and zh. Zero console errors and zero horizontal overflow in the screenshots. Agent-browser exercised All-Jao visitor Try again and the slow state at both widths, with 1 of 2 launch parts ready and Back to activities visible.
