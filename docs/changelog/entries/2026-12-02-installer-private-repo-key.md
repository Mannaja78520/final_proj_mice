---
date: 2026-12-02
kind: improved
prs: -
area: installer
title: A private friend app (All-Jao) installs with a key already on the PC, a key on a USB stick, one browser sign-in, or a new key for that PC
---
Problem: All-Jao-Games is private; on a new PC the install could only skip it, and no key may ever be in the public repo or a download.
Method: after the public apps the installer tries, in order, a key in ~/.ssh, a key on a plugged-in USB stick (folder mice_keys, passphrase typed once or MICE_KEY_PASS and never logged, --forget-key removes the copy), ONE browser sign-in (Git Credential Manager), and last a new per-PC ed25519 key that you paste on GitHub once. Nobody at the screen or --no-signin: skipped with the manual steps.
