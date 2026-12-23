---
date: 2026-12-24
kind: improved
prs: -
area: hub
title: Activities page goes full screen and stays full screen
---
Problem: visitors saw the browser bar on the activities page, and full screen would drop on every page change.
Method: the page goes full screen on the first tap and opens activities over itself. Staff leave with Esc, F11 or a 2 second hold on the title.
Also fixed: a very long activity name no longer makes a phone scroll sideways, and the cards no longer jump when they load.
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /guest/, 390 and 1280 px, console errors 0, opened an activity and came back in full screen, switched all four languages, held the title to reach /admin, long names at 360 px; layout shift 0.001 on a slow network (no video, ffmpeg is not installed).
By: 2026-12-24 00:10 claude - Activities page goes full screen and stays full screen
