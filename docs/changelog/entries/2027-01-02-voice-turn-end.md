---
date: 2027-01-02
kind: fixed
prs: -
area: hub
title: Voice: answers 0.7 s sooner when a Thai question clearly ended
---
Problem: after any question that is not saved word for word, the page waited 1.5 s of quiet.
Method: a Thai question word followed by a polite particle also ends the turn after completeSilenceMs (data: config/voice_intents.json turnEnd).
Numbers: wait after speech 1.5 s to 0.8 s for such questions (the configured values; not timed with a real microphone). Risk: a speaker who pauses 0.8 s after "...ไหมคะ" and goes on is cut off.
Fixed before: no
By: 2027-01-02 06:32 claude - Voice: answers 0.7 s sooner when a Thai question clearly ended
