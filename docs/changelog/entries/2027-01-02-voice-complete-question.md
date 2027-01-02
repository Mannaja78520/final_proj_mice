---
date: 2027-01-02
kind: improved
prs: -
area: hub
title: Voice answers a saved question about 0.7 s sooner
---
Problem: a conversation turn always waited 1.5 s of quiet, also after a saved question already heard whole.
Method: the helper marks a whole saved question; the page then waits conversation.completeSilenceMs (800, 0 = off).
Numbers: wait after the last word 1.5 s to about 0.8 s (simulated microphone); 284 of 302 saved questions qualify. docs/experiments/experiment-records.md.
By: 2027-01-02 02:37 claude - Voice answers a saved question about 0.7 s sooner
Web skills: none - only a wait time in the page's recorder changed, no markup, style or text.
Web proof: the page's recorder and loop ran in node (check_voice_early_hear); web_look pictures at phone and desktop, no new console error.
