---
date: 2026-12-02
kind: fixed
prs: -
area: hub
title: Voice and face status answer at once again: the slow hardware check is reused instead of run on every status request
---
Problem: since the hardware auto-pick (#325) every Voice health request ran a ~7 s Windows driver query (health 7.34 s, hub socket dropped, 8 full-QC failures).
Method: the device list is read once per hour (config/gpu_vendors.json inventoryCacheSeconds), kept on disk, and status requests never wait for it (refresh in the background).
Numbers: fake 1.5 s query -> health snapshot < 0.5 s, one read for many callers (check_health_fast).
