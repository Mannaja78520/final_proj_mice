---
date: 2026-12-11
kind: fixed
prs: -
area: studio
title: Dance from video no longer drifts the waist to one side
---
Problem: heading from video added up hip turns without limit, so skipped frames left the waist stuck to one side.
Method: on observable frames the heading stays within headingAnchorDegrees (10) of the way the hips face.
Numbers: replayed clip, median heading error 123-136 deg before, 7-8 deg after (docs/experiments/experiment-records.md).
By: 2026-12-11 16:25 claude - Dance from video no longer drifts the waist to one side
