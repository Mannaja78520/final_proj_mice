---
date: 2026-12-03
kind: new
prs: -
area: hub
title: Separate Photobooth APOE card/ports and selectable Hub/TV guest launcher
---
Problem: main only cloned Photobooth APOE without its Hub card, partner config, or port separation (colliding on 8121/8123), web apps like APOE could not be hidden, and organizers lacked a separate touchscreen TV guest screen.
Method: Added apps/photobooth-apoe/, config/partners.json photobooth-apoe (8131/8133), ApoeAdapter with 8121->8131 env migration for existing NUCs, web-app hide support, per-tool TV guest selection (/api/extensions/guest), and the /guest/ touchscreen launcher.
By: 2026-12-03 20:53 gemini - Photobooth APOE card and ports, the visitor screen, tools to choose for it
By: 2026-12-03 21:54 gemini - Lab Test card behind the technical switch
By: 2026-12-03 22:01 gemini - fixes the user asked for while trying it: way back, hidden tools, slow list, hide button, flicker
