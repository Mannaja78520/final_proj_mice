---
date: 2026-12-26
kind: new
prs: -
area: voice
title: A more natural Thai voice made on this PC is the robot's default, with tuning on the Voice page
---
Problem: the robot's Thai voice sounded stiff and artificial, was split inside some phrases, and could not be adjusted on the page.
Method: OmniVoice copying a synthetic reference clip, run by a small helper on this PC; checks for empty, cut-off and broken-up sound with a retry; the feeling voice stands in when it cannot run; the Voice page sets speed, sound quality and words said wrong. A long pause inside a phrase is closed up; Unload keeps the helper off until the robot speaks again; unsaved word rows stay when switching language; online voices no longer drop out of the voice tiles when a voice of this PC is chosen.
Numbers: a new line in about 0.5-1.0 s on this laptop, a repeated line about 0.03 s; see docs/experiments/experiment-records.md (2026-12-26).
By: 2026-12-26 14:16 claude - A more natural Thai voice made on this PC is the robot's default, with tuning on the Voice page

Late plan: the files were named in the task file only after the first code commit; the goal and the approach were written before it.

Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: Voice page, 390 and 1280 px, console errors 0, chose the Nong voice, the Faster speed, detailed quality and added a word row (test server with its own settings; no login, no sound made).
