---
date: 2026-12-03
kind: new
prs: -
area: hub
title: Separate Photobooth APOE card/ports and selectable Hub/TV guest launcher
---
Problem: main only cloned Photobooth APOE without its Hub card, partner config, or port separation (colliding on 8121/8123), web apps like APOE could not be hidden, and organizers lacked a separate touchscreen TV guest screen.
Method: Added apps/photobooth-apoe/, config/partners.json photobooth-apoe (8131/8133), ApoeAdapter with 8121->8131 env migration for existing NUCs, web-app hide support, per-tool TV guest selection (/api/extensions/guest), and the /guest/ touchscreen launcher.
