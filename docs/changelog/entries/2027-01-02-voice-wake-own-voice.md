---
date: 2027-01-02
kind: improved
prs: -
area: hub
title: Voice: the robot's own voice starts loading when Voice starts
---
Problem: the robot's own voice started loading only at the first new line, so that line was spoken by another voice.
Method: Voice start and the model preload now also start the own-voice helper.
Numbers: helper load 40-74 s on the owner's laptop (docs/experiments/experiment-records.md, 2027-01-02).
By: 2027-01-02 04:41 claude - Voice: the robot's own voice starts loading when Voice starts
Web skills: none - one sentence of text added to the Voice help in four languages, no layout or control change.
Web proof: docs/changelog/looks/voice-speed2.json - pictures of the four help pages, looked at by another AI.
