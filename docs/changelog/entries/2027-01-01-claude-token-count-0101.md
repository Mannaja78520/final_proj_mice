---
date: 2027-01-01
kind: fixed
prs: -
area: ai
title: Claude quota numbers count every message once
---
Problem: one percent of Claude quota looked 2 to 3 times bigger than it is, so a round could start that did not fit any more.
Method: a message that stands in several transcript rows counts once, and a file that leaves the newest 50 keeps its tokens in the total. Numbers saved by the old counting are thrown away once.
Numbers: 6 transcripts were counted 2.1 to 2.7 times too high; 8 of 34 steps of the total went down.
Fixed before: (write 'no', or '#<PR>, #<PR> - <what still went wrong>')
By: 2027-01-01 17:52 claude - Claude quota numbers count every message once
