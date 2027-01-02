---
date: 2026-12-25
kind: new
prs: -
area: voice
title: Optional Google AI Studio voices: live or made ahead, off by default
---
Problem: there was no easy way to use a Google AI Studio voice, and no control over what would be sent.
Method: a card on the Voice page (voice, speaking style, live speaking, names, lines made ahead); live speaking and names are off until a signed-in person turns them on; checked with a stand-in for Google (no real key yet).
By: 2026-12-25 06:56 claude - Optional Google AI Studio voices: live or made ahead, off by default

Late plan: the code was written before the plan was put in the task file.
A PC where Gemini was already picked for speaking must now turn “Speak new answers live” on to hear answers that were not made ahead.
Part of `voice-human-tone`.
Cross-app reason: a face greeting must tell the voice app whose name it carries, so the name is not sent to Google.

Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: Voice page Google card and four Help pages, 390 and 1280 px, console errors 8 (the demo voice helper has no Google route), opened the card and read its controls; a very long error text wraps after the fix; the hint line above the voice list appears when the card is first opened and moves the fields down once, after the click.
