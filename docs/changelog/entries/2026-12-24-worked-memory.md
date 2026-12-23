---
date: 2026-12-24
kind: new
prs: -
area: tools
title: Every AI now sees what was already tried on the same files or error, whether it worked, and what it cost
---
Problem: an AI could repeat a way that had already failed on the same files, because nobody wrote down what was tried.
Method: tools/worked.py keeps what was tried, with evidence and tokens, on this PC; yield --failed-way and release --done record it by themselves, and claim, check, the brief and the advisor show it as advice, never a ban.
By: 2026-12-24 01:30 gemini - tools/worked.py, capture in handoff.py yield/release, advice in claim/check/brief/ai_advisor, check_worked
By: 2026-12-24 04:50 claude - shared files left out, same way on overlapping files is one lesson, advice first in the brief, rule line for --failed-way and --way
