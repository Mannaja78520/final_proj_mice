---
date: 2026-12-27
kind: improved
prs: -
area: camera
title: Found where the grey bars in the PC camera picture start
---
Problem: grey bars pass through the PC camera picture at times; it was not known where they start.
Method: read the raw camera stream before Windows decodes it. Pieces of the picture are already missing there. What triggers the bad periods is not known yet, and the app still paints the bars over.
Numbers: docs/experiments/experiment-records.md, section 2026-12-27 Grey bars.
By: 2026-12-27 13:44 claude - Found where the grey bars in the PC camera picture start
