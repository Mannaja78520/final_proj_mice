---
date: 2026-12-23
kind: fixed
prs: -
area: tools
title: AI Watch starts again by itself after an update; before, it stayed off until someone turned it on
---
Problem: each update of the AI Watch code stopped it; the restart lost the space in "Program Files" and died at once.
Method: start the new process with a real argument list; an OFF pressed in between stays OFF.
Numbers: a two-line test shows the old call always fails here; after the 7 updates in this PC log AI Watch stayed off from 13 seconds to 3 minutes, until something else started it.
By: 2026-12-23 23:38 claude - AI Watch starts again by itself after an update; before, it stayed off until someone turned it on
