---
date: 2026-12-25
kind: fixed
prs: -
area: voice
title: Voice says English words whole instead of clipping them
---
Problem: the Thai voice guessed English words (motor, Photobooth, Hub) and lost the last sound of MICE.
Method: each word gets the spelling that read back best, in config/voice_say.json; the screen text is unchanged.
Numbers: takes read back right, before then after: motor 0/3 to 2/3, Photobooth 0/3 to 3/3 (docs/experiments/experiment-records.md).
By: 2026-12-25 17:33 claude - Voice says English words whole instead of clipping them
