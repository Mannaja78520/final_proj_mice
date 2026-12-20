---
date: 2026-12-20
kind: fixed
prs: -
area: tools
title: Deploy test waits for the sign-in before talking to the test PC
---
Problem: the full deploy test hung 15 minutes on "Error starting guest session (current status is: starting)" because it talked to Windows before the sign-in finished.
Method: it now waits for the Guest Additions sign-in property first, then asks for the desktop.
By: 2026-12-20 11:50 claude - Deploy test waits for the sign-in before talking to the test PC
