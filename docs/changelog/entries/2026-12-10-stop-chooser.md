---
date: 2026-12-10
kind: improved
prs: -
area: hub
title: Stop MICE asks what to stop
---
Problem: Stop MICE closed everything at once, and robots and motors were left powered.
Method: a window lists the apps that run and the boards that are connected; tick what stops, or stop everything. A ticked board goes to its safe state (nong lets its servos go, motors off).
Numbers: check_stop_chooser on fake boards; not yet run on a real robot.
By: 2026-12-10 22:44 claude - Stop MICE asks what to stop
