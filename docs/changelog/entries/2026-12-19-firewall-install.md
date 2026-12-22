---
date: 2026-12-19
kind: new
prs: -
area: installer
title: MICE asks Windows once at install to let phones and other PCs open it
---
Problem: a phone could not open Photobooth on a PC until someone typed a firewall command by hand.
Method: the installer adds one port-based rule MICE-LAN (all profiles) after one Windows Allow popup; the Fix MICE network shortcut repeats it; uninstall removes it.
By: 2026-12-19 02:39 claude - MICE asks Windows once at install to let phones and other PCs open it
