# Web pages: no more blank pages and console errors

Owner: gemini
Queue-reason: repair_pr
Priority: urgent
Tier: normal
Queue: auto
Conversation: auto-20270102152916
Lease-until: 2027-01-02 16:14 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 15:29 +0700
Branch: gemini/web-empty-states
Last commit:
Plan:
Kind: project

## Goal
The user wants every web page to look good and be free of bugs (user 2026-12-31). A person who is not a
programmer must never see a blank page: every page says in plain words what it is, why it is empty and what
to press next, in four languages.

## Requirements and decisions
- 2026-12-31 user: fix bugs on every app page, modern and friendly look, work split across AIs.
- Not yours: shared/web/ (claude, shared look: use its classes, do not edit), apps/faces/enroll.html (another
  thread), the Hub-opens-guest bug and the Apps Script page, apps/lab-test, apps/gacha, Home, Studio
  (task web-lang-mix).
- Never open a real camera. No rewrite in React or Rust.

## Doing now
Seen on a demo hub, logged out: apps/voice shows tabs and nothing under them; apps/room is one line and a log
in box; apps/ai-status is two bare links; apps/all-jao gets a 404 in the console; apps/faces gets 503 errors
in the console when the partner app is not installed. Find each cause in the code before changing it, give
each state a friendly card with one clear action, stop requests that can only fail. Edit sources only
(templates), run python tools/build_web.py. Check: tools/web_look.py shoot at 390 and 1280 px, no console
errors, python qc/run_qc.py --changed --quiet. One PR per app or one small PR with the reason, change-log entry
with the Web skills and Web proof lines.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/ai-status/index.html` | Added loading, signed-out, and empty state cards + `.topbar a.btn` styles | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/ai-status/status.js` | Checked `/api/whoami` before `/api/ai-status` and wired empty/gate/error states | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/ai-status/lang/{en,ja,th,zh}.json` | Added 4-language strings for AI work states | staged | `run_qc.py --changed` | uncommitted |
| `apps/all-jao/index.html` | Added `#gameEmpty` retry card when All-Jao fails to start | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/all-jao/lang/{en,ja,th,zh}.json` | Added 4-language strings for All-Jao empty/error card | staged | `run_qc.py --changed` | uncommitted |
| `apps/faces/index.html` | Gated watcher-backed fetches on `/api/faces/state` ok and slowed down-poll to 30s | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/index.html` | Added loading, signed-out, and empty state cards | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/room.css` | Styled `.topbar a.btn`, `.room-gate`, and login box widths | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/room.js` | Checked `/api/whoami` before `/api/room` and wired empty/gate/error states | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/tech.html` | Added `#tech-login-card` signed-out gate card | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/tech.js` | Checked `/api/whoami` before `/api/tech-room` and handled `mice-auth` | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/room/lang/{en,ja,th,zh}.json` | Added 4-language strings for Room and Tech states | staged | `run_qc.py --changed` | uncommitted |
| `apps/voice/index.template.html` | Added `#voiceLoading`, `#voiceSignedOut` cards and hid `#voiceTabbed` initially | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/voice/index.html` | Built from template | staged | `check_web_look`, `check_web_skills` pass | uncommitted |
| `apps/voice/index.legacy.html` | Built from template | staged | `run_qc.py --changed` | uncommitted |
| `apps/voice/app.js` | Checked `/api/whoami` before loading and gated `pollFace()`/`loadCamera()` on `helperReady` | staged | `check_voice_view` (25/25) pass | uncommitted |
| `apps/voice/help/{en,ja,th,zh}.html` | Documented Voice signed-out and checking cards in 4 languages | staged | `check_web_look` pass | uncommitted |
| `apps/voice/lang/{en,ja,th,zh}.json` | Added 4-language strings for Voice loading/signed-out states | staged | `run_qc.py --changed` | uncommitted |
| `docs/changelog/entries/2026-12-31-web-empty-states.md` | Change-log entry with `Web skills:` and `Web proof:` | staged | `check_changelog` (16/16), `check_web_skills` (16/16) | uncommitted |
| `docs/changelog/looks/web-empty-states.json` | `web_look` demo hub shots (14/14, 0 errors, 0 overflow) + Codex review answers | staged | `check_web_look` (64/64) | uncommitted |
| `docs/CHANGELOG.md` | Rebuilt change log | staged | `check_changelog` (16/16) | uncommitted |

## Facts found
- Before screenshots: taken by claude on 2026-12-31 on a demo hub (web_look.demo_hub).
- 2027-01-02: `python qc/run_qc.py --changed --quiet` ran 5964 passed, 7 failed (4 voice-helper / node parallel-crowd crashes with exit 3221225725 while GPU was 100% busy, `check_voice_view` passed 25/25 alone, `check_changelog` passed 16/16 once changelog/look files were staged, `check_systems` passed 20/20 after deleting leftover `nong/main_python_set_nong/web/_qcraw_19808_2813.html`).
- 2027-01-02: `check_web_look` (64/64) and `check_web_skills` (16/16) passed.
- 2027-01-02: `origin/main` is 66 commits ahead of `gemini/web-empty-states` (5 ahead).

## Done
- Friendly empty, loading, and signed-out cards with 4-language strings across Voice, Command room, Technician page, AI work, All-Jao, and Faces; gated calls to avoid 401/503 console errors.
- Verified with `check_web_look` (64/64), `check_web_skills` (16/16), `check_changelog` (16/16), `check_systems` (20/20), and `check_voice_view` (25/25).

## Next
1. Push `gemini/web-empty-states`, open PR with `auto-merge`, and watch GitHub QC (noting the branch is 66 commits behind `origin/main` if conflicts arise).

## Blocked
- nothing

## Status check
- 2027-01-02 15:27 +0700 (gemini): error: conversation "auto-20270102150717" not found
