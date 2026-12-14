---
date: 2026-12-14
kind: improved
prs: -
area: tools
title: Suppress Windows console window flashes in tools and qc subprocesses
---
Problem: Non-interactive subprocess calls in tools/ and qc/ lacked CREATE_NO_WINDOW on Windows, flashing console windows when run from background scripts or AI agents.
Method: Added creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) to 311 non-interactive subprocess calls across 146 files in tools/ and qc/, leaving interactive foreground CLI calls untouched.
By: 2026-12-14 13:41 gemini - Suppress Windows console window flashes in tools and qc subprocesses
