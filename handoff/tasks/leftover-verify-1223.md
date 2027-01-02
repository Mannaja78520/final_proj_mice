# Real PC, VM and robot checks left over from merged tasks

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: blocked
Waiting-for: hardware
Updated: 2026-12-24 19:55 +0700
Branch: claude/leftover-verify-1223
Last commit: -
Plan: -

## Goal
Finish the real-hardware, VM and packaged-app checks that merged tasks left open. The code of each one is on main.

## Requirements and decisions
- 2026-12-23, user (project thread): close merged tasks (audit item 4). Their unfinished checks are collected here so none is lost.
- The full old task files stay in git: `git log --diff-filter=D -- handoff/tasks/<task>.md`.
- Take one line at a time. Remove a line only with its measured result in the PR or in docs/experiments/experiment-records.md.

## Doing now
Nothing. Each line below waits for its own condition.

## File status
Baseline: 066cf058. No edits.

## Facts found
- `python tools/handoff.py tidy` lists merged tasks that still have a file.

## Done
- Nothing yet.

## Next
1. Clean Windows. Proven on GitHub's Windows on 2026-12-24 (row 3 of the install test in experiment-records.md): install, check, second install, uninstall, no leftovers. Still open, needs a PC or VM that does not freeze: a restart after the install, and a Windows without Git and Python (so the uninstaller's removal of the tools and Python rules it installed itself has never run). Covers deploy-qc-1203, deploy-test-full-1220 and vm-winget-uninstall-1205.
2. Packaged MiceHub.exe. Proven on 2026-12-24: the program updates itself from a throwaway repo (13 of 13). Still open: live partner app update while apps run, a minimal Python environment, cold font. Covers app-update-win-path-1205, partner-update-1205, hub-cold-font-1205.
3. Clean PC: `test.ps1` with `$env:MICE_FACETEST_ZIP`, numbers into experiment-records.md. Covers full-test-1204.
4. Robot nong 67, needs the user's OK for motion: one full dance per song with camera and mic. Covers nong-show-stall-1217.
5. Robot nong 67: find why SD writes fail in the middle of an upload; user decides if the rebuilt `liblwip.a` goes into every build. Covers nong-wifi-speed-1217.
6. Skills that are not in `.agents/skills`: list them with source and license before copying. Covers portable-skills-1213.
7. Friend draft PRs for face zones: ChocolateOwO/Face_Regonize#7, Kittifirst/Photobooth-APOE#25, Kittifirst/APOE#8 (wait for their owners). Covers face-zones (PR #692 merged).
8. Technician page (`/app/room/tech.html`): user looks at the page; real boards and cameras not tried yet. Covers tech-room-1224 (PR #678 merged).
9. Own voice recording: when the owner records into `.local/voice_source/new_recording/`, cut usable parts, check one speaker, let owner listen, then add as a voice. Covers voice-own-recording (PR #710 merged).
10. Voice playful: update main folder and restart hub if running this code; user picks a voice and hears it on robot speaker; user decides Ollama models folder and teasing approach. Covers voice-playful-1224 (PR #691 merged).

## Blocked
- Lines 4 and 5: robot not reachable on 2026-12-22.
