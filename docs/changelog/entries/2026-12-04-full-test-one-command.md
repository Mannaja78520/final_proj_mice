---
date: 2026-12-04
kind: new
prs: -
area: install
title: One command now tests a whole PC: quality checks, every app on every chip, the secret face zip and a few event videos
---
Problem: a new PC had no single way to prove it works: QC, the speed tests on every chip and the face pack were separate hand steps.
Method: `test.ps1` (or `python tools/full_test.py`) runs hardware read, QC, the face zip (path, env variable or a file window, sha256 checked), a few Drive event videos and every app on every chip, then writes a summary and charts; no zip means everything else runs and the summary says the face tests were not run; speed tests are skipped while another program uses the graphics chip above 20 %.
Numbers: tested against fakes only (check_full_test, 37 checks); not yet run on a real PC, the real pack or the real Drive download.
By: 2026-12-04 04:54 claude - One command now tests a whole PC: quality checks, every app on every chip, the secret face zip and a few event videos
