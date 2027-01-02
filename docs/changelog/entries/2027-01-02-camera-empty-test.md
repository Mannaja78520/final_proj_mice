---
date: 2027-01-02
kind: fixed
prs: -
area: camera
title: The Cameras page is tested with no camera, a failed search and a retry
---
Problem: No test opened the Cameras page with no camera, so a page that says nothing, or that waits for ever, would not be noticed.
Method: The local model wrote a browser test with made-up answers (no real camera is opened): waiting, no camera, a failed search, then one camera. It turns red for each of three breaks made on purpose.
Fixed before: no
By: 2027-01-02 15:35 claude - The Cameras page is tested with no camera, a failed search and a retry
