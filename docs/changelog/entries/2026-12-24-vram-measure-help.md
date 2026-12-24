---
date: 2026-12-24
kind: fixed
prs: -
area: qc
title: The graphics memory test prints its help instead of starting
---
Problem: `python tools/vram_measure.py --help` or a typing mistake took the PC-wide QC lock and would have stopped the real Voice.
Method: An unknown word prints the help and ends. A test runs `--help` and a wrong word.
Numbers: -
By: 2026-12-24 07:09 claude - The graphics memory test prints its help instead of starting
