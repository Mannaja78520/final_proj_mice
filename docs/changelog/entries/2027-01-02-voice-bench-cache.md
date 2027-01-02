---
date: 2027-01-02
kind: fixed
prs: -
area: hub
title: Voice timing tool says when a line came from the cache
---
Problem: tools/voice_chain_bench.py made a cached line look as if new speech took 0.02 s.
Method: a voice column, the time the sound was made or the word cached.
Numbers: new lines on the test helper: sound made in 0.44-0.47 s, first sound 1.2 s after the words are heard; a saved line shows cached.
Fixed before: no
By: 2027-01-02 07:16 claude - Voice timing tool says when a line came from the cache
