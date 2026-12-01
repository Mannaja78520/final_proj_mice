# Find and merge duplicate functions within each app

Owner: claude:vdelor
Updated: 2026-12-01 03:05 +0000
Branch: claude/project-thread-vdelor
Last commit: this checkpoint
Plan: A60-1

## Goal
User 2026-12-01: check for duplicated helpers inside ONE app (cross-app is fine),
measure how much code/tokens they cost, merge into one where safe, judge OOP;
also say per merge if it risks breaking anything and whether speed/memory change.

## Doing now
Merging the duplicates found (list below), behaviour unchanged.

## File status
Baseline: 6da5d6a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/dedupe-helpers-1201.md` | task file | done | n/a | this checkpoint |

## Facts found
- Audit scripts (jscpd 4 + AST/acorn function hashes) ran in the cloud scratchpad; numbers in the PR body.
- Live code (no patches/, vendor/, built app.js) = 179k lines; copy-paste within an app < 1.2% everywhere except tools (6.7%, the thesis bundle copy) and main_python/web_gemini+web_ox (48%, user chose to keep /g/ /o/ in A45-13).
- patches/ folders = 30 MB, ~637k lines of old full-file snapshots (3.5x the live code) - every repo-wide grep hits them.
- tools/build_complete_thesis_bundle.py == tools/build_thesis_bundle.py except one line where the copy has a bug (\n\n becomes a real newline inside a JS string).
- apps/voice/app.js builds <option> by hand in ~16 places.

## Done
- (none yet)

## Next
1. Merge, run the touched checks, changelog, PR.

## Blocked
- nothing
