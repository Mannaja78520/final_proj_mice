---
date: 2026-12-17
kind: fixed
prs: -
area: nong
title: Nong: a new pose mid-move no longer stops the arm first
---
Problem: a POSE, JOINT or JOG that arrived while the arm was moving restarted the move from speed 0, so the arm stopped dead and set off again.
Method: the firmware keeps each joint's current speed when the new pose is the same way, cut so the joint never passes the new pose or its speed cap; a joint that turns back starts from rest as before. Needs a firmware flash.
By: 2026-12-17 15:25 claude - Nong: a new pose mid-move no longer stops the arm first
