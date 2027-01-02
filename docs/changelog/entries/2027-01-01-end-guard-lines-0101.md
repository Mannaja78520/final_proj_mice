---
date: 2027-01-01
kind: fixed
prs: -
area: ai
title: The end-of-turn reminder finds the newest message with any line break in it
---
Problem: a newest message with a special line break inside (U+2028, U+2029 or U+0085, common in pasted text) was skipped, so the reminder reported the work of an older turn.
Method: the transcript is cut into rows only at a real new line. Written by the model on this PC (Muse, 203 seconds), with the red check written first; a stronger AI read the change.
Fixed before: no
By: 2027-01-01 22:00 claude - The end-of-turn reminder finds the newest message with any line break in it
