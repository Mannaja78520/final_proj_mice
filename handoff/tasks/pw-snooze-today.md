# Password box: do not remind me again today

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2027-01-01 19:50
Left: changed QC, PR, merge, hub rebuild and restart
ETA-why: QC queue on a busy laptop
Kind: project
Conversation:
Lease-until: 2027-01-01 18:52 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 18:07 +0700
Branch: claude/pw-snooze-today
Last commit: 267b3d2d
Plan: -

## Goal
The own-password box gets a "don't remind me again today" choice (user 2027-01-01, project thread).

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
shared/web/MICE-password.js: new button quiet until local midnight; Remind me later becomes 1 hour (else both are the same; told the user). 4 languages, Help, check_hub_login_page.
Files: shared/web/MICE-password.js (the buttons; check_hub_login_page); shared/web/lang/th.json, ja.json, zh.json (button words); main_python/web/help/parts/accounts.html and the built main_python/web/help.html (one sentence); shared/web/lang/help/th.json, ja.json, zh.json (that sentence). Looked at with tools/web_look.py.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 267b3d2d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2027-01-01-password-box-not-today.md` | - | added | not run | uncommitted |
| `main_python/web/help.html` | - | modified | not run | uncommitted |
| `main_python/web/help/parts/accounts.html` | - | modified | not run | uncommitted |
| `qc/checks/check_hub_login_page.py` | - | modified | not run | uncommitted |
| `shared/web/MICE-password.js` | - | modified | not run | uncommitted |
| `shared/web/lang/help/ja.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/th.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/zh.json` | - | modified | not run | uncommitted |
| `shared/web/lang/ja.json` | - | modified | not run | uncommitted |
| `shared/web/lang/th.json` | - | modified | not run | uncommitted |
| `shared/web/lang/zh.json` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- check_hub_login_page + check_guest_signin: 30 pass. Headless Edge 4 languages x 390/1280 ok.

## Next
1. QC --changed, PR with auto-merge, follow to merge, rebuild + restart MiceHub.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
