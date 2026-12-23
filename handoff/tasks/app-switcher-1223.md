# Every app reaches every other app; check languages and functions

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: 14ecdf09
Lease-until: 2026-12-24 00:01 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 23:16 +0700
Branch: claude/app-switcher-1223
Last commit: -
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
Baseline: 1e0bad0a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/index.html` | status role so counts translate | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `apps/faces/lang/en.json` | add missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `apps/faces/lang/ja.json` | add missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `apps/faces/lang/th.json` | add missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `apps/faces/lang/zh.json` | add missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `apps/lab-test/lang/ja.json` | add missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `apps/lab-test/lang/th.json` | add missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `apps/lab-test/lang/zh.json` | add missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `config/lab_tests.d/noncam.json` | Japanese and Chinese test names | changed | not run live (hub serves main) | this checkpoint |
| `docs/CHANGELOG.md` | rebuilt | changed | not run | this checkpoint |
| `docs/changelog/entries/2026-12-23-app-switcher.md` | change log entry | changed | not run | this checkpoint |
| `handoff/tasks/app-switcher-1223.md` | this task | changed | not run | this checkpoint |
| `main_python/web/home/parts/modules.js` | status role so the empty text translates | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `main_python/web/hub.html` | rebuilt | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `shared/web/MICE-ui.js` | Apps menu in the top bar | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `shared/web/lang/en.json` | add Apps menu and missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `shared/web/lang/ja.json` | add Apps menu and missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `shared/web/lang/th.json` | add Apps menu and missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |
| `shared/web/lang/zh.json` | add Apps menu and missing words | changed | QC --changed; headless preview 390/1280/1440 | this checkpoint |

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
