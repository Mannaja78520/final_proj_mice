---
date: 2027-01-02
kind: fixed
prs: -
area: hub
title: Voice: hears in 0.4 s again - no more models than the graphics card holds
---
Problem: at start Voice also loaded a spare answer model and the English hearing model; with the local AI and the robot's own voice the 12 GB graphics card overflowed and hearing took 4-6 s.
Method: the spare model loads only when the local AI is not ready; only Thai hearing loads at start (`local.hear.preload`), other languages are downloaded; a fresh hearing model is warmed with silence; Voice starts the local AI itself.
Numbers: hear 4-6 s to 0.32-0.46 s, end of hearing to first spoken sentence 4.4-7 s to 0.4-1.2 s (`tools/voice_chain_bench.py`, synthetic Thai questions, RTX 5070 Ti laptop, test helper, no real microphone); first hearing after start 3.7 s to 2.5 s; the first English question takes 5.7 s, later ones 2.7 s (English hearing is still to be looked at).
Fixed before: no
By: 2027-01-02 05:55 claude - Voice: hears in 0.4 s again - no more models than the graphics card holds
