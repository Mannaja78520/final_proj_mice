# Speed up our code as much as possible (never lower quality)

Owner: claude
Updated: 2026-12-01 10:00 +0700
Branch: claude/project-thread-i9qfa4
Last commit: this checkpoint
Plan: user 2026-12-01 "มีการเพิ่มความเร็วโค้ดให้มากที่สุดเท่าที่เป็นไปได้ด้วยได้ไหม"

## Goal
Profile our apps (hub, voice), fix the biggest real-time hot spots (p95/p99 first), record before/after numbers. Never reduce quality. Friend repos untouched.

## Doing now
Hub: GET handlers wait for a whole network / USB sweep when the cache expires (cloud: /api/cameras, /api/modules p95 ~7 s). Fix: serve the last answer and refresh in the background (discovery.Finder, hub_probe.probe_usb_all, cam_relay.pc_devices); ask other hubs in parallel (hub_modules.remote_modules).

## File status
Baseline: 6da5d6a (origin/main)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/discovery.py` | serve stale + background sweep | pending | not run | uncommitted |

## Facts found
- main_python/discovery.py:153 Finder.find holds the lock across the whole sweep; every caller after `ttl` waits for it.
- main_python/hub_probe.py:351 probe_usb_all: 8 s cache, a probe of all cables takes 3-5 s (measured 2026-08-19), run inside GET handlers.
- main_python/cam_relay.py:242 pc_devices caches only a non-empty list: no webcam = ffmpeg list on every /api/cameras.
- main_python/hub_modules.py:232 remote_modules asks each other hub one after another, 6 s timeout each.

## Done
- Cloud baseline (hub alone, no boards): /api/cameras p50 58 / p95 7265 ms; /api/modules p50 1.8 / p95 7296 ms.

## Next
1. Hub fix + QC check + numbers. 2. Voice /ask and /transcribe under load.
