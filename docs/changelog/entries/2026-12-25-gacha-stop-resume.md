---
date: 2026-12-25
kind: fixed
prs: 681
area: gacha
title: Gacha: a stopped or jammed turn no longer makes the next prize turn twice, and the search gives up in one fixed time
---
Problem: after STOP or a jam between magnets the next prize could move two pockets; a search that rolled off again had no overall deadline.
Method: the board remembers pockets already advanced and a mid-pocket stop; one deadline for the whole search.
Numbers: motion simulation only; not yet flashed to the real dispenser.
By: 2026-12-25 11:50 claude - Gacha: a stopped or jammed turn no longer makes the next prize turn twice, and the search gives up in one fixed time
