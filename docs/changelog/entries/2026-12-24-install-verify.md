---
date: 2026-12-24
kind: fixed
prs: -
area: installer
title: The installer waits for the face app and installs Photobooth again
---
Problem: in an empty Windows test PC the installer ended red. Photobooth's own setup refused to run because their main has a new folder layout, and the face app got only 45 seconds for its first start, with no reason shown when it failed.
Method: Photobooth's setup now runs from the release it belongs to and the app is then updated to main; the last check waits up to 5 minutes for the face app and, when it stops, shows the end of its log.
By: 2026-12-24 09:43 claude - The installer waits for the face app and installs Photobooth again
