# Fix phone and label bugs on our web pages, keep the old look

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 16:42 +0700
Branch: claude/ui-bugs-0101
Last commit: 5265ac1e
Plan: -

## Goal
Fix bugs on our own web pages and keep the old look (user 2026-12-31: other parts first, old look is better).

## Requirements and decisions
- 2026-12-31, project thread: only our apps, never friend apps; keep the old look.
- Hardcoded Thai text is another task (web-lang-mix, PR 766); not touched here.

## Doing now
Small phone and wording fixes. Checked with Edge pictures at 390 and 1280 px, then QC.
- docs/CHANGELOG.md
- docs/changelog/entries/2027-01-01-ui-bugs-0101.md
- docs/changelog/looks/ui-bugs-0101.json
- handoff/tasks/ui-bugs.md
- main_python/web/help.html
- main_python/web/help/index.template.html
- main_python/web/home/parts/login.js
- main_python/web/home/parts/top.html
- main_python/web/home/style.css
- main_python/web/hub.html
- nong/main_python_set_nong/web/style.css
- shared/web/lang/help/ja.json
- shared/web/lang/help/th.json
- shared/web/lang/help/zh.json
- shared/web/lang/ja.json
- shared/web/lang/th.json
- shared/web/lang/zh.json

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 267b3d2d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | phone and wording fix | modified | changed QC on PC, Edge pictures | this checkpoint |
| `docs/changelog/entries/2027-01-01-ui-bugs-0101.md` | phone and wording fix | added | changed QC on PC, Edge pictures | this checkpoint |
| `docs/changelog/looks/ui-bugs-0101.json` | phone and wording fix | added | changed QC on PC, Edge pictures | 44123f58 |
| `main_python/web/help.html` | phone and wording fix | modified | changed QC on PC, Edge pictures | d313205f |
| `main_python/web/help/index.template.html` | phone and wording fix | modified | changed QC on PC, Edge pictures | d313205f |
| `main_python/web/home/parts/login.js` | phone and wording fix | modified | changed QC on PC, Edge pictures | d313205f |
| `main_python/web/home/parts/top.html` | phone and wording fix | modified | changed QC on PC, Edge pictures | d313205f |
| `main_python/web/home/style.css` | phone and wording fix | modified | changed QC on PC, Edge pictures | 3cb2f641 |
| `main_python/web/hub.html` | phone and wording fix | modified | changed QC on PC, Edge pictures | 3cb2f641 |
| `nong/main_python_set_nong/web/style.css` | phone and wording fix | modified | changed QC on PC, Edge pictures | 3cb2f641 |
| `shared/web/lang/help/ja.json` | phone and wording fix | modified | changed QC on PC, Edge pictures | d313205f |
| `shared/web/lang/help/th.json` | phone and wording fix | modified | changed QC on PC, Edge pictures | 3cb2f641 |
| `shared/web/lang/help/zh.json` | phone and wording fix | modified | changed QC on PC, Edge pictures | d313205f |
| `shared/web/lang/ja.json` | phone and wording fix | modified | changed QC on PC, Edge pictures | d313205f |
| `shared/web/lang/th.json` | phone and wording fix | modified | changed QC on PC, Edge pictures | 767d78c5 |
| `shared/web/lang/zh.json` | phone and wording fix | modified | changed QC on PC, Edge pictures | d313205f |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Studio bottom bar covering the sliders in a full-page picture is the fixed Stop bar, not a bug.
- Language menu showing English with Thai text: not reproduced on studio, help, home.

## Done
- Fixes applied, checked in Edge at 390 and 1280 px with the demo hub.

## Next
1. python qc/run_qc.py --changed --quiet --jobs 2, push, open PR.

## Blocked
- nothing
