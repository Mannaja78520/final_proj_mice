# Hub app cards open the guest page: sign-in instead, guest switch easy to find

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-31 20:10
Left: QC, PR, merge, restart Hub
ETA-why: code and browser check done; CI takes about 15 min
Kind: project
Conversation:
Lease-until: 2026-12-31 19:51 +0700
Status: doing
Waiting-for:
Updated: 2026-12-31 19:26 +0700
Branch: claude/hub-guest-redirect
Last commit: f59cba81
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

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 08b3d186

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-31-hub-guest-redirect.md` | - | added | not run | uncommitted |
| `docs/changelog/looks/hub-guest-redirect.json` | - | added | not run | uncommitted |
| `main_python/main.py` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/show_mode.py` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/help.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/help/parts/hub.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/home/parts/apps_manage.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/home/parts/apps_manage.js` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/home/parts/login.js` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/home/parts/top.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
| `main_python/web/home/style.css` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | f59cba81 |
| `main_python/web/hub.html` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | f59cba81 |
| `qc/checks/check_extensions.py` | guest redirect and switch fix | modified | browser check on isolated hub passed; check_extensions, check_ways_in passed | 2600f36d |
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
- nothing merged yet

## Next
1. QC --changed, changelog, PR, restart Hub.

## Blocked
- nothing
