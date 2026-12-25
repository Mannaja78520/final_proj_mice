---
date: 2026-12-25
kind: new
prs: -
area: voice
title: The playful voice manner teases with prepared lines
---
With the playful manner chosen, Thai small talk is answered at once with a prepared teasing line; information questions still go to the saved answers and the model. The lines are editable in config/voice_teasing.json. The default manner is unchanged.
Also fixed: a PC whose character kept an older copy of the voice styles never got the playful wording.
Numbers: unseen small talk 3 of 10 matched, information 10 of 10 left to the model, 0 wrong matches (docs/experiments/experiment-records.md).
Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/voice/ on the demo hub, 390, 768 and 1280 px, console errors 5 (all 503, the demo hub has no voice helper), typed a question, pressed Ask with a stubbed prepared-line answer: badge says prepared line, page width overflow 0, layout shift at most 0.002. Seen and not from this change: a very long unbroken word leaves the answer card.
Late plan: the code was written and checked before the task file existed; the plan was added and argued before the push.
By: 2026-12-25 02:12 claude - The playful voice manner teases with prepared lines
