---
date: 2026-12-24
kind: fixed
prs: -
area: gacha
title: Prize machine stops smoothly on the hall, first dispense primes the wheel
---
Problem: the motor pulsed stop-start near the magnet, could overshoot to the next one, and the first dispense did not prime the wheel.
Method: ramp the speed up and down, brake once on the hall, search back and forth if missed, separate slow 2-pocket first dispense. Calibration also turns steadily and times the pass across the magnet.
Problem: a holder that slid back behind the magnet it stopped on counted that magnet again, so the next prize stayed in the same pocket.
Method: starting off the hall, a magnet seen within less than half a pocket of travel is not counted.
Late plan: the work started as a board test and grew while testing; the plan was written before the push
By: 2026-12-24 15:46 claude - Prize machine stops smoothly on the hall, first dispense primes the wheel

Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: gacha Machines table and help pages (th, en, ja, zh), 390 and 1280 px, console errors 0, opened the Machines tab and watched the live column refresh
