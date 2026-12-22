# Export + Import CSV/xlsx for hand-edited tables

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation: csv-xlsx-1217
Lease-until: 2026-12-17 11:29 +0700
Status: doing
Waiting-for:
Updated: 2026-12-17 10:44 +0700
Branch: claude/table-import-export-1217
Last commit: cb1b6c4b
Plan: -

## Goal
Every table the user edits by hand can be exported and imported as CSV and .xlsx, with a preview, a backup and undo.

## Requirements and decisions
- 2026-12-17, project thread: phase 1 = Export + Import (CSV, .xlsx), UTF-8 BOM, preview/diff + per-row errors, automatic backup + one-click undo, never apply silently, one shared helper, reuse gacha_sheet.py, Help in 4 languages.
- 2026-12-17, project thread: no live Google Sheet auto-sync in this phase. "Sync now" from a URL was optional; left out.

## Doing now

- open PR, label auto-merge

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ce398301

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/help/en.html` | - | modified | not run | d380fe1d |
| `apps/faces/help/ja.html` | - | modified | not run | d380fe1d |
| `apps/faces/help/th.html` | - | modified | not run | d380fe1d |
| `apps/faces/help/zh.html` | - | modified | not run | d380fe1d |
| `apps/faces/index.html` | - | modified | not run | d380fe1d |
| `apps/gacha/help/en.html` | - | modified | not run | d380fe1d |
| `apps/gacha/help/ja.html` | - | modified | not run | d380fe1d |
| `apps/gacha/help/th.html` | - | modified | not run | d380fe1d |
| `apps/gacha/help/zh.html` | - | modified | not run | d380fe1d |
| `apps/gacha/index.html` | - | modified | not run | d380fe1d |
| `apps/voice/help/en.html` | - | modified | not run | d380fe1d |
| `apps/voice/help/ja.html` | - | modified | not run | d380fe1d |
| `apps/voice/help/th.html` | - | modified | not run | d380fe1d |
| `apps/voice/help/zh.html` | - | modified | not run | d380fe1d |
| `apps/voice/index.html` | - | modified | not run | d380fe1d |
| `apps/voice/index.legacy.html` | - | modified | not run | d380fe1d |
| `apps/voice/index.template.html` | - | modified | not run | d380fe1d |
| `docs/CHANGELOG.md` | - | modified | not run | d380fe1d |
| `docs/changelog/entries/2026-12-17-table-import-export.md` | - | added | not run | d380fe1d |
| `docs/friend/reconize_help_package/help/en.html` | - | modified | not run | d380fe1d |
| `docs/friend/reconize_help_package/help/ja.html` | - | modified | not run | d380fe1d |
| `docs/friend/reconize_help_package/help/th.html` | - | modified | not run | d380fe1d |
| `docs/friend/reconize_help_package/help/zh.html` | - | modified | not run | d380fe1d |
| `docs/systems.json` | - | modified | not run | d380fe1d |
| `docs/systems/app-gacha.md` | - | modified | not run | d380fe1d |
| `docs/systems/hub-web.md` | - | modified | not run | d380fe1d |
| `docs/systems/qc.md` | - | modified | not run | d380fe1d |
| `docs/systems/shared-web.md` | - | modified | not run | cb1b6c4b |
| `main_python/hub_api_tables.py` | - | added | not run | 0cd72cc6 |
| `main_python/hub_auth.py` | - | modified | not run | 0cd72cc6 |
| `main_python/main.py` | - | modified | not run | 0cd72cc6 |
| `main_python/table_io.py` | - | added | not run | d380fe1d |
| `qc/checks/check_table_io.py` | - | added | not run | d380fe1d |
| `shared/web/MICE-tables.js` | - | added | not run | d380fe1d |
| `shared/web/lang/ja.json` | - | modified | not run | d380fe1d |
| `shared/web/lang/th.json` | - | modified | not run | d380fe1d |
| `shared/web/lang/zh.json` | - | modified | not run | d380fe1d |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- main_python/table_io.py: codec, diff, preview token, backups.
- main_python/hub_api_tables.py: the 11 tables and /api/tables/* routes.
- qc/checks/check_table_io.py: 67 ok.

## Done
- shared helper + API + QC check (67 ok, `python qc/run_qc.py table_io`).

## Next
1. shared/web UI script, mount on 3 pages, Help, changelog, `python qc/run_qc.py --changed --quiet`, PR.

## Blocked
- nothing

- 2026-12-17: UI + Help + 4 langs + changelog done; import reads .csv .tsv .xlsx .ods. check_visual_language has 6 failures on this PC, the same 6 on a clean origin/main worktree (not from this branch).
