# Add non-browser QC check for hub_video

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 13:33 +0700
Branch: gemini/test-hub-video-1214
Last commit: bb80bdad
Plan: -

## Goal
Implement Test Gap #3 from `C:\Users\manma\Downloads\test-gaps-2026-12-14.md`: add a non-browser QC check (`qc/checks/check_hub_video.py`) for `main_python/hub_video.py` and `/api/video/*` routes.

## Requirements and decisions
- 2026-12-14 (parent task / test-gaps-2026-12-14.md #3): Test `hub_video.py` without a browser using a local HTTP server + fake `yt-dlp` script in a temp dir, free port, and direct `/api/video/*` calls: Drive/Dropbox link conversion, direct vs `yt-dlp` selection, `keep` count pruning, and human-readable error messages.

## Doing now
Wrapping up: syncing handoff, committing, pushing `gemini/test-hub-video-1214`, opening PR with `auto-merge` label, and cleaning up worktree.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bb80bdad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | `run_qc.py --changed --quiet` (118 passed, 0 failed) | uncommitted |
| `docs/changelog/entries/2026-12-14-test-hub-video-1214.md` | Added changelog entry | added | `changelog.py build` | uncommitted |
| `docs/systems/hub-studio.md` | - | modified | not run | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `docs/systems/nong-sim.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | Rebuilt system header via `systems.py build` | modified | `run_qc.py --changed --quiet` (118 passed, 0 failed) | uncommitted |
| `qc/checks/check_hub_video.py` | Added non-browser QC check for `hub_video.py` and `/api/video/*` | added | `run_qc.py --only check_hub_video` (46 ok, 0 failed); `run_qc.py --changed --quiet` (118 passed, 0 failed) | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `main_python/hub_video.py` (lines 257-345, 348-430): `Links._new_file` keeps `old[:keep * 2]` files (sparing `state == "working"` jobs); `_plain` sniffs `ftyp` / EBML bytes when server sends `application/octet-stream`; `_fetch` rewrites `shares` and never falls back to `yt-dlp` if a share returns HTML/HTTP error.
- `main_python/hub_api_studio.py` (lines 18, 340-393): exposes `/api/video/fetch`, `/api/video/lan`, `/api/video/put`, `/api/video/sound`, `/api/video/file`, and allows swapping `hub_api_studio.LINKS` in QC.

## Done
- Created `qc/checks/check_hub_video.py` covering Drive/Dropbox share link conversion, direct vs fake `yt-dlp` routing, `keep` count pruning, `say()` + URL/size guards, and `/api/video/*` routes (46 ok, 0 failed).
- Rebuilt `docs/systems/` (`systems.py build`) and `docs/CHANGELOG.md` (`changelog.py new/build`).
- Verified `python qc/run_qc.py --changed --quiet`: 118 passed, 0 failed in 17.6s.

## Next
1. Push branch, open PR, and add `auto-merge` label.

## Blocked
- nothing
