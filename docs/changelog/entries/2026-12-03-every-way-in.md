---
date: 2026-12-03
kind: fixed
prs: 354
area: hub
title: Every app opens by every way in: card, visitor screen, show mode, typed address, admin, phone
---
Problem: Both photo booths said "Kiosk not paired" unless their own start script had opened the tab; visitors had no way back from Photobooth, All-Jao and Reconize, saw staff buttons and an invisible "Tap to play"; the visitor screen stayed on "cannot connect" after a hub restart; /app/gacha without the last slash was broken; in show mode a visitor at the hub PC could stop the hub.
Method: The hub pairs the browser when the booth is opened (main_python/partner_enter.py); one visitor mode for every page (Mice.Visitor, Mice.Stage, Mice.PartnerPage); apps made for visitors are the default on the visitor screen; tools/entry_check.py opens every app by 9 ways in a real browser.
Numbers: Status of a friend app that is not running 5.0 s to 0.2-0.5 s, list of friend apps 4.0 s to 0.5 s (laptop, 2026-12-03, docs/experiments/experiment-records.md).
By: 2026-12-03 22:37 claude - reviewed Gemini's and the NUC thread's work, fixed the ways in and the speed
