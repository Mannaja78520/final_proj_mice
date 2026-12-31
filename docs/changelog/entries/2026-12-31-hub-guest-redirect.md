---
date: 2026-12-31
kind: fixed
prs: -
area: hub
title: Guest mode no longer sends app buttons silently to the Guest page; one clear on/off switch
---
Problem: with Guest mode on and nobody signed in, an app button on the Hub jumped to the Guest page without saying why.
Method: the button now opens sign-in, then the chosen app; Guest mode has its own on/off box at the top of every Hub tab.
Fixed before: no
Also: signing in with the shipped password still asks for a new one before opening the page; --alone with its app shut to guests shows a page instead of looping.
Numbers: layout shift (slow network, 390 px, Guest on) 0.073 before reserving the box height, 0.031 after.
Late plan: the fix was found by reproducing first, so the file list was written after the code.
Web proof: /admin, 390 and 1280 px, console errors 0, clicked the Reconize card, signed in, pressed the Guest mode button (isolated test hub).
Web skills: webapp-design, impeccable (rules applied, launcher not run), break-ui (very long page address at 320 px: no sideways scroll), fix-layout-shift (measured in Edge, no video), agent-browser (CLI not used, the same checks ran in Playwright).
By: 2026-12-31 19:09 claude - Guest mode no longer sends app buttons silently to the Guest page; one clear on/off switch
