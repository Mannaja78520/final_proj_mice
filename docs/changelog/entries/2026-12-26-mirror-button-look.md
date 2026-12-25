---
date: 2026-12-26
kind: improved
prs: -
area: camera
title: Camera view: the Mirror button turns blue while it is on
---
Problem: a real-camera test showed the Mirror button looked the same on and off.
By: 2026-12-26 00:09 claude - Camera view: the Mirror button turns blue while it is on
Web skills: webapp-design (white on #1d4ed8 contrast, same 2px border so nothing moves), impeccable (the on state must be visible), agent-browser (headless click at 360px), break-ui (very long camera name, both buttons stay on screen), fix-layout-shift (button boxes equal before and after the click at 360, 768, 1440px).
Web proof: headless Chrome on a demo server at 360, 390, 768, 1280 and 1440px: aria-pressed true, console errors 1 (the demo server has no favicon), no page errors, scrollWidth equals width, no page errors; pictures of the on state in docs/changelog/looks/mirror-button-look.json. Real FHD camera test of the Mirror click before this change: picture flipped and restored.
