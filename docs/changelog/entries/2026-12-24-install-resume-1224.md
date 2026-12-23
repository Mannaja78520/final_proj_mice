---
date: 2026-12-24
kind: fixed
prs: -
area: installer
title: Installing again after a stop no longer asks for disk space it already used
---
Problem: after an install was cut off, running the same command again stopped with "Not enough disk space", because it asked for the full size again.
Method: the disk check takes off what is already there. The log now ends with one line that says how the install ended, and the clean-Windows test reads it and also notices when Windows restarts by itself.
Late plan: the edits were made during the night test as each fault showed itself; the plan was written before the tests were finished.
By: 2026-12-24 01:09 claude - Installing again after a stop no longer asks for disk space it already used
