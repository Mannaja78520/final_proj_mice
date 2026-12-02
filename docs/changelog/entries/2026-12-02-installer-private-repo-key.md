---
date: 2026-12-02
kind: improved
prs: -
area: installer
title: A private friend app (All-Jao) installs after one step: this PC makes its own SSH key, you paste it on GitHub once
---
Problem: All-Jao-Games is private; on a new PC the install could only skip it, and sharing the owner's own SSH key to other machines is unsafe.
Method: after the public apps, the installer makes a new ed25519 key for this PC (own file, never overwrites one), shows the public half, opens github.com/settings/ssh/new, waits until `ssh -T` accepts it, then clones over SSH (key kept in the repo config). Nobody at the screen or --no-signin: skipped with the manual steps.
