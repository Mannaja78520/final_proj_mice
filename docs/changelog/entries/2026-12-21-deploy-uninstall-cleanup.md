---
date: 2026-12-21
kind: fixed
prs: -
area: installer
title: Installer uninstall timeout, .ollama manifest, and Win11 26300 noise
---
Problem: VM Run 9 failed 7/8 uninstall (Python 3.13 took >3 min, triggering the 180s break and skipping Python Launcher, VC++ 2022, and FFmpeg) and 8/8 leftovers (unrecorded .ollama folder plus Win11 26300 OS noise); Run 10 hit Sticky Keys from Shift nudges, a hard NEM spinlock during repeat, and a leftover empty-exe Python313 folder.
Method: Raise Remove-Tools per-program timeout to 10 min with /norestart, remove dead Python313 residue and empty parent folder, record fresh %USERPROFILE%\.ollama in install_manifest.jsonl, add genuine Win11 26300 noise to config/deploy_qc.json, and switch guest.py keepalive to Left Ctrl with pause/resume NEM deadlock recovery.
Numbers: Run 10b (docs/experiments/experiment-records.md) passed 7/8 full steps (196 min, uninstall 316s clean) and cut leftovers from 21 to 1 before the final Python313 residue fix.
By: 2026-12-21 02:57 gemini - Installer uninstall timeout, .ollama manifest, and Win11 26300 noise
