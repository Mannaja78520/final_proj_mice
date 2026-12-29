---
date: 2026-12-25
kind: fixed
prs: -
area: voice
title: The feeling voice waits for a sleeping laptop GPU
---
Problem: on a laptop the feeling voice sometimes ran on the CPU (25-42 s a line), because the GPU question was given up after 1.5 s and a sleeping GPU answers in 2.3 s.
Method: wait up to 5 s. This PC can also switch its own recorded voice on with voice/own_voice.json, with no file changed in Git.
Numbers: on the GPU, 0.9-5.1 s a line for 1.8-10.5 s of audio (RTX 5070 Ti Laptop).
By: 2026-12-25 01:19 claude - The feeling voice waits for a sleeping laptop GPU
