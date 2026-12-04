# Every app by every way in (review of the web work of 2026-12-03)

Owner: claude:4nyj2b
Conversation: project thread "Review and fix Gemini's web changes"
Lease-until:
Status: done
Updated: 2026-12-04 10:05 +0700
Branch: claude/project-thread-4nyj2b
Last commit: 25ba9148

Plan: -

## Goal
User 2026-12-03: check what Gemini changed on the web, whether it is really fast, fix it, push it,
let the NUC load it, and check that every app opens by every way in.

## Who did what (in order)
1. gemini:60aa2e60, 20:27-22:33: /guest/ screen, Photobooth APOE card and ports, Lab Test card (PR #353).
2. claude, NUC thread (claude/project-thread-uuufg4), 21:51-22:36: show mode, /admin, STT retry, face device pair.
3. claude:4nyj2b, from 22:37: merged both, entry fixes, speed, tools/entry_check.py, QC.

## Doing now
Nothing. Landed in #354, #357 and #358.

## Facts found
- Photobooth's "Kiosk not paired" is a browser without their one-time pairing. main_python/partner_enter.py
  does what their start script does, per browser, when somebody opens the booth.
- Both booths use ONE cookie name (pb_device_main) on 127.0.0.1: pairing one unpairs the other. Entering
  through the hub heals it; two booths open side by side in one browser profile will still fight.
- A closed port on Windows loopback is silent, not refused: every dead partner cost the whole timeout.
- Face_Regonize origin/main has had the opt-in NPU hook since 20:27 (cca7b86). The NUC only needs git pull.

## Next
1. NUC (its own thread): APOE booth ports, an active event in Photobooth, a real phone.
2. `check_video_page` "Remove takes the device off the list" failed once on GitHub and passed on a rerun: its 8 s wait may be too short.

## Blocked
- nothing
