---
date: 2026-12-21
kind: fixed
prs: -
area: installer
title: Installer uninstall timeout, .ollama manifest, and Win11 26300 noise
---
Problem: VM Run 9 failed 7/8 uninstall (Python 3.13 took >3 min, triggering the 180s break and skipping Python Launcher, VC++ 2022, and FFmpeg) and 8/8 leftovers (unrecorded .ollama folder plus Win11 26300 OS noise).
Method: Raise Remove-Tools per-program timeout to 10 min with /norestart, remove empty Python parent folder, record fresh %USERPROFILE%\.ollama in install_manifest.jsonl, and add genuine Win11 26300 noise to windowsNoise in config/deploy_qc.json.
Numbers: Run 9 raw record in docs/experiments/experiment-records.md; Run 10 verification pending.
By: 2026-12-21 02:57 gemini - Installer uninstall timeout, .ollama manifest, and Win11 26300 noise
