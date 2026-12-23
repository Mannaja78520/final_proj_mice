# Every app reaches every other app; check languages and functions

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: 14ecdf09
Lease-until: 2026-12-24 01:23 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 00:38 +0700
Branch: claude/app-switcher-1223
Last commit: 189432a5
Plan: -

## Goal
"Have all the web pages been checked, no bugs, every app linked to every other app (every pair, both directions), and every language and function checked?"

Part of `real-test-1223`.
Cross-app reason: one shared Apps menu and its words touch every app page together; splitting would leave pages that cannot reach each other.

## Requirements and decisions
- 2026-12-23, user in project thread: every app can open every other app (all pairs); check four languages and functions; fix what is broken.
- 2026-12-23, user standing approval: fixes may go to friend repos' main (backup branch first).

## Doing now
Apps menu and words done and checked in a read-only preview; next PR, then function checks and friend apps' way back to the hub.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b3d6fabc

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/index.html` | status role so counts translate | modified | QC --changed; headless preview 390/1280/1440 | fdd6e46e |
| `apps/faces/lang/en.json` | add missing words | modified | QC --changed; headless preview 390/1280/1440 | bf300402 |
| `apps/faces/lang/ja.json` | add missing words | modified | QC --changed; headless preview 390/1280/1440 | fdd6e46e |
| `apps/faces/lang/th.json` | add missing words | modified | QC --changed; headless preview 390/1280/1440 | fdd6e46e |
| `apps/faces/lang/zh.json` | add missing words | modified | QC --changed; headless preview 390/1280/1440 | fdd6e46e |
| `apps/lab-test/lang/ja.json` | add missing words | modified | QC --changed; headless preview 390/1280/1440 | fdd6e46e |
| `apps/lab-test/lang/th.json` | add missing words | modified | QC --changed; headless preview 390/1280/1440 | fdd6e46e |
| `apps/lab-test/lang/zh.json` | add missing words | modified | QC --changed; headless preview 390/1280/1440 | fdd6e46e |
| `config/lab_tests.d/noncam.json` | Japanese and Chinese test names | modified | not run live (hub serves main) | fdd6e46e |
| `docs/CHANGELOG.md` | rebuilt | modified | not run | bf300402 |
| `docs/changelog/entries/2026-12-23-app-switcher.md` | change log entry | added | not run | bf300402 |
| `main_python/web/home/parts/modules.js` | status role so the empty text translates | modified | QC --changed; headless preview 390/1280/1440 | fdd6e46e |
| `main_python/web/hub.html` | rebuilt | modified | QC --changed; headless preview 390/1280/1440 | fdd6e46e |
| `qc/checks/check_studio_open_settings.py` | - | modified | not run | d603e33f |
| `shared/web/MICE-ui.js` | Apps menu in the top bar | modified | QC --changed; headless preview 390/1280/1440 | d603e33f |
| `shared/web/lang/en.json` | add Apps menu and missing words | modified | QC --changed; headless preview 390/1280/1440 | bf300402 |
| `shared/web/lang/help/ja.json` | - | modified | not run | d603e33f |
| `shared/web/lang/help/zh.json` | - | modified | not run | d603e33f |
| `shared/web/lang/ja.json` | add Apps menu and missing words | modified | QC --changed; headless preview 390/1280/1440 | bf300402 |
| `shared/web/lang/th.json` | add Apps menu and missing words | modified | QC --changed; headless preview 390/1280/1440 | bf300402 |
| `shared/web/lang/zh.json` | add Apps menu and missing words | modified | QC --changed; headless preview 390/1280/1440 | bf300402 |

## Facts found
- shared/web/MICE-ui.js TopBar.apps - the "Apps" menu on every page with header.topbar; reads /api/apps on open.
- /app/latest-results/ is installed on one PC only (not in this repo), so it has no menu.
- {} dictionary entries match only inside .statline or [role=status] (MICE-lang.js).

## Done
- Nothing landed yet.

## Next
1. Commit, check functions, friend apps, QC, PR.

## Blocked
- nothing

