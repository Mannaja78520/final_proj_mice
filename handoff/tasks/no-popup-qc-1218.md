# QC check_polite opens a visible python console on the user's screen

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-18 00:28 +0700
Branch: claude/no-popup-qc-1218
Last commit: -
Plan: -

## Goal
User 2026-12-18: a cmd window still popped up although it was reported fixed. Find the real cause by measuring, fix it, confirm with numbers.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
Opening the PR with auto-merge.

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
- Window-event hook on the PC caught two windows (922x517, ConsoleWindowClass): 00:22:54 python.exe from check_polite's Start-Process, 00:29:30 `agy.exe --version` from `agy --bg-updater` under `agy usage` in a QC run.
- agy reads AGY_CLI_DISABLE_AUTO_UPDATE.

## Done
- check_polite x3 after fix: 0 windows from it. agy usage x5 with the variable: 0 --bg-updater, 0 --version processes.

## Next
1. Nothing after merge. The hook keeps logging on the PC in ~/.claude/popwatch/.

## Blocked
- nothing
- agy ignores the value "1"; only "true" stops the updater (measured 2026-12-18: age ~/.gemini/antigravity-cli/last_check.timestamp, run agy usage, see whether the file is touched). The updater runs once per interval, so a plain rerun proves nothing.
