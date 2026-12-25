---
date: 2026-12-24
kind: new
prs: -
area: hub
title: AI tools log in to boards and the hub with the login saved on this PC
---
Problem: the login helper lived in a folder on one PC that git ignores, so other AIs did not know it and asked the user to log in.
Method: tools/board_login.py reads the login saved in Windows, tries once, never shows it, and prints one line for a person when it is missing or refused. The lab tests use it.
By: 2026-12-24 20:51 claude - AI tools log in to boards and the hub with the login saved on this PC
