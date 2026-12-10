---
date: 2026-12-10
kind: fixed
prs: -
area: hub
title: Release non-MICE and errored serial ports after USB scan
---
Problem: Hub USB scan could hold an ESP32/non-MICE serial port open until cable replug (usb_close called inside non-reentrant ent["lock"] on error, silent ports kept open, _usb_get leaking handle/entry on settle failure).
Method: Moved usb_close() outside ent["lock"] in hub_probe.py, closed silent non-MICE ports when idle, and closed/removed _usb_open entry on _usb_get() failure in hub_usb.py.
By: 2026-12-10 18:18 gemini - Release non-MICE and errored serial ports after USB scan
