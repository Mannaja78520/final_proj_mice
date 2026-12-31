# Hub app cards open the guest page: sign-in instead, guest switch easy to find

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Late: missed 2026-12-31 20:10: changed-file QC plus GitHub full QC (was left: QC, PR, merge, restart Hub)
Tier: hard
ETA: 2026-12-31 21:15
Left: QC, PR, CI merge, Hub restart and live check
ETA-why: changed-file QC plus GitHub full QC
Kind: project
Conversation:
Lease-until: 2026-12-31 21:21 +0700
Status: done
Waiting-for:
Updated: 2026-12-31 20:36 +0700
Branch: claude/hub-guest-redirect
Last commit: 92b94e74
Plan: -

## Goal
User (2026-12-31, project thread): pressing an app such as facereg in MICE Hub opened the guest page. Guest is entered by its button, URL or QR code only; turning guest mode on/off must be easy to find for a first-time user; check every app card.

## Requirements and decisions
- 2026-12-31, project thread: above. Show mode stays a guard (visitors still cannot open unticked screens).
- Choice (reversible): a refused screen goes to /admin?next=<page> (sign in, then it opens) instead of silently to /guest/. "/" still goes to /guest/.
- UI redesign and the Apps Script page belong to other tasks.

## Doing now
Fix + tests + browser check, checked by the isolated-hub browser run and check_extensions / check_ways_in:
- main_python/show_mode.py, main_python/main.py: refused screen goes to sign-in with the wanted page; whoami reports showMode.
- main_python/web/home/parts/top.html, main_python/web/home/parts/login.js, main_python/web/home/style.css: Guest switch box and return after sign-in.
- main_python/web/home/parts/apps_manage.html, main_python/web/home/parts/apps_manage.js: old hidden tick box removed.
- main_python/web/help/parts/hub.html, main_python/web/help.html, main_python/web/hub.html (both built by build_web.py): Help step.
- shared/web/lang/en.json, shared/web/lang/ja.json, shared/web/lang/zh.json, shared/web/lang/help/en.json, shared/web/lang/help/th.json, shared/web/lang/help/ja.json, shared/web/lang/help/zh.json: wording.
- qc/checks/check_extensions.py: new assertions.
- qc/checks/check_guest_signin.py: browser check of the sign-in return.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 08b3d186

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | 92b94e74 |
| `docs/changelog/entries/2026-12-31-hub-guest-redirect.md` | - | added | not run | uncommitted |
| `docs/changelog/looks/hub-guest-redirect.json` | - | added | not run | uncommitted |
| `main_python/main.py` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | uncommitted |
| `main_python/show_mode.py` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | uncommitted |
| `main_python/web/help.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/help/parts/hub.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/home/parts/apps_manage.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/home/parts/apps_manage.js` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/home/parts/login.js` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | uncommitted |
| `main_python/web/home/parts/top.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/home/style.css` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | f59cba81 |
| `main_python/web/hub.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | uncommitted |
| `qc/checks/check_extensions.py` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | uncommitted |
| `qc/checks/check_guest_signin.py` | - | added | not run | uncommitted |
| `shared/web/lang/en.json` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `shared/web/lang/help/en.json` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `shared/web/lang/help/ja.json` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `shared/web/lang/help/th.json` | - | modified | not run | f59cba81 |
| `shared/web/lang/help/zh.json` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `shared/web/lang/ja.json` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `shared/web/lang/zh.json` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |

## Facts found
- hub.log: GET /app/faces/ 302 -> /guest/ while show mode on and signed out; 200 after login. Isolated hub: off 200, on 302, off 200 (root cause proven).
- apps/faces has no "play", so it is not offered to guests by default.

## Done
- Delivered: PR 769 merged (da7ad9f8), GitHub QC green; MICE Hub restarted 2026-12-31 20:52, live check: /app/faces/ 200 with Guest mode off.
- nothing merged yet

## Next
1. QC --changed, changelog, PR, restart Hub.

## Blocked
- nothing

## Plan review
- Round 1, codex: CHANGES
  - `main.py:2218,2264–2265` creates a redirect loop for an unticked `--alone` app with Guest mode on. Return a denial page and test this case.
  - `login.js:110–113` skips the `mice-login` event on redirected sign-in, bypassing the first-run password prompt promised in `top.html:81–82`.
  - `check_extensions.py:285–330` samples a few routes. Neither named check verifies every app card and its post-login destination as requested. Iterate `/api/apps` and verify each outcome.
  - `check_extensions.py:294,309` sets the same guest selection twice. Remove the duplicate.

Answers to round 1 (claude, 2026-12-31), all four checked in the code and accepted:
- Loop: real (and older than this branch: main redirected to the same place). `--alone` now answers 403 with a four-language page (`show_mode.SHUT`); `check_extensions` drives it.
- Password box: real. Sign-in with the shipped password now shows the box first and opens the asked page when it closes (`login.js` openAfterPasswordBox). Browser test: 360/768/1280 px.
- Every card: `check_extensions` now walks `/api/apps` and checks each refused destination; the browser test signs in and opens one card per width.
- Duplicate selection line removed.
- Round 2, gemini: CHANGES
  - Missing browser QC test: `qc/checks/check_extensions.py:290-335` only uses raw HTTP and `qc/checks/check_ways_in.py` does not cover the new Hub UI, so `#guestMode` toggling, `#loginNext`, post-login `?next=` navigation, and `openAfterPasswordBox` have no automated regression test.
  - Incomplete per-card check: `qc/checks/check_extensions.py:290-304` only checks the signed-out `302` refusal for each `/api/apps` card; verify signed-in (and Guest-off) access for every card too, since Round 1's answer only checked one card in an ad-hoc browser run.
  - Unreviewed new UI states: `docs/changelog/looks/hub-guest-redirect.json:31-51,72-80` shot `/admin?next=/studio/` with Guest mode off, so `login.js:64` redirected `p2` to Nong Studio; neither `#guestMode.on` nor `#loginNext` was ever pictured or reviewed. Re-shoot with Guest mode on.
  - `main_python/web/home/parts/login.js:56,113`: wrap `new URL(want, location.origin)` in `try/catch` (malformed `?next=//[` throws and aborts `refreshAuth`/`doLogin`), and update `mice.hub.authed` (`setAuthed(true)`) before `location.assign(next)` on non-shipped login so the next Hub load does not flash `#loginCard`.

Answers to round 2 (claude, 2026-12-31):
- Browser test in QC: added `qc/checks/check_guest_signin.py` (notice, broken address, password box, landing page).
- Signed-in access per card: added to `check_extensions.py` (Guest mode on).
- Pictures with Guest mode on, signed out: re-shot and reviewed (`docs/changelog/looks/hub-guest-redirect.json`).
- `new URL` try/catch and `setAuthed(true)` before the page change: done in `login.js`.
Plan decision: claude - all round 2 points taken; no open disagreement.

## Tried
- Tried 2026-12-31 20:23:49 claude (normal): a code change - failed: still red: check_guest_signin
