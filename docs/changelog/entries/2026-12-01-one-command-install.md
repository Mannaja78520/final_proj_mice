---
date: 2026-12-01
kind: new
prs: -
area: install
title: Install MICE on a new Windows PC with one command, with or without a graphics card
---
Problem: a new PC needed Python, Git, Node, Ollama, models and the friend apps installed by hand, in the right order, with the right GPU settings.
Method: one PowerShell line (install.ps1) gets Git and Python, then tools/install_mice.py does the rest in plain Thai/English: it looks at the GPU (NVIDIA, AMD, Intel or none) and picks the backend, installs a portable Ollama and the Thai model, downloads the hearing models, sets up the friend apps, makes desktop shortcuts and keeps the PC awake. Run it again to repair or update: finished steps are skipped. No internet gives a clear message and changes nothing.
