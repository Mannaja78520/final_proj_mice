---
date: 2026-12-02
kind: fixed
prs: -
area: installer
title: Friend apps install more reliably: Python 3.13 and Node are added when needed, a clone never hangs
---
Problem: on the NUC the install log showed Reconize failing (it needs `py -3.13`, the PC had 3.12) and a clone waiting 18 minutes for a GitHub sign-in nobody could see, so the first install took 40 minutes and ended with a broken Reconize tile.
Method: the installer installs Python 3.13 for Reconize when `py -3.13` is missing (winget, else python.org), requires Node 22.12+, clones with no sign-in prompt, a 30-second stall limit and three tries, adds a friend app to the hub only after its setup finished, and prints only one address when there is no network.
