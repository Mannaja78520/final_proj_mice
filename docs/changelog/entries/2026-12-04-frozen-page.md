---
date: 2026-12-04
kind: fixed
prs: 357
area: shared-web
title: A page that froze for a moment shows the hub's answer, not "could not load"
---
Problem: On a browser just started, Windows sometimes takes 9-13 seconds to hand over the emoji font. The page was frozen that long, and its own timeout then beat the answer that was already there, so the tools list said it could not load until somebody pressed Try again.
Method: A timeout that fires late means the page slept; it looks at the answer first (`Mice.Api` in shared/web/mice-ui.js).
By: 2026-12-04 07:20 claude - found the cause with a browser trace, fixed it
