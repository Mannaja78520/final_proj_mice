---
date: 2027-01-02
kind: fixed
prs: -
area: hub
title: Voice: the robot voice stays a woman's voice on lines with English words
---
Problem: a Thai line with English words or codes came out male-pitched, was retried 4 times and then spoken by another voice.
Method: English words are written as Thai sounds before the line is spoken (config/voice_latin.json); short codes are spelled.
Numbers: 50 venue lines through the speech helper (12 steps, speed 1.2, RTX 5070 Ti laptop): refused lines 12 to 2; mean time for lines ending with the male polite word 0.90 s to 0.65 s. The 2 still refused have no English.
Fixed before: no
Late plan: a further small change on the same task branch; one function and a word list.
By: 2027-01-02 07:01 claude - Voice: the robot voice stays a woman's voice on lines with English words
