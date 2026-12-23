---
date: 2026-12-23
kind: new
prs: -
area: hub
title: Command room: see every app on one page
---
Problem: To know what each app was doing, staff had to open the apps one by one.
Method: A new Command room page reads every app in one call, lists what needs attention, shows what is happening right now (voice questions and answers with who asked and from which device, who is at each camera, shows, prizes, and for admins which AI is working), shows which apps work together, and can start a closed app. Only signed-in staff can see it; questions are kept in memory only. The picture checker (web_look) now also reads Help files the Hub sends as plain text.
Numbers: Layout shift on a slow phone load 0.0006, on desktop 0.0015; no sideways scroll at 320 px with 43 example cards.
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/room/, 390 and 1280 px, console errors 0, signed in, asked a real question through the voice helper and saw it under Right now, checked the Help section in th, en, zh and ja
By: 2026-12-23 23:42 claude - Command room: see every app on one page
