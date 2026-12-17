# Export + Import CSV/xlsx for hand-edited tables

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation: csv-xlsx-1217
Lease-until: 2026-12-17 12:02 +0700
Status: doing
Waiting-for:
Updated: 2026-12-17 10:02 +0700
Branch: claude/table-import-export-1217
Last commit: -
Plan: -

## Goal
Every table the user edits by hand can be exported and imported as CSV and .xlsx, with a preview, a backup and undo.

## Requirements and decisions
- 2026-12-17, project thread: phase 1 = Export + Import (CSV, .xlsx), UTF-8 BOM, preview/diff + per-row errors, automatic backup + one-click undo, never apply silently, one shared helper, reuse gacha_sheet.py, Help in 4 languages.
- 2026-12-17, project thread: no live Google Sheet auto-sync in this phase. "Sync now" from a URL was optional; left out.

## Doing now
Buttons on the gacha, voice and faces pages (shared script in shared/web/), then Help, changelog, QC.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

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
