---
date: 2026-12-02
kind: new
prs: -
area: hub
title: Optional Windows IR camera reader, opt-in 24 MP offline photo mode, and per-app realtime/offline mode registry
---
Method: added WinRT MediaFrameSourceGroup IR reader (main_python/cam_ir.py), config-driven tiled multi-scale photo mode reusing apps/faces wrappers (config/photo_mode.json, main_python/photo_mode.py), and per-app mode registry (config/app_modes.json, main_python/app_modes.py) keeping partner realtime defaults unchanged.
