# Recover Prasan project Help and experiment records

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:pr463
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-13 09:04 +0700
Branch: codex/prasan-help-463-1213
Last commit: -
Plan: -

## Goal
Recover four-language Prasan project Help, changelog, and experiment records from PR #463, which conflicts with main.

## Doing now
Bring across the Help source and translations, preserve both experiment records, rebuild generated Help and changelog, and verify.

## File status
Baseline: 4e1a9a72; planned paths, no implementation edits yet.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-help-463-1213.md` | Task | added | not run | uncommitted |
| `main_python/web/help/parts/hub.html` | English Help | pending | not run | uncommitted |
| `main_python/web/help.html` | Built Help | pending | not run | uncommitted |
| `shared/web/lang/help/th.json` | Thai Help | pending | not run | uncommitted |
| `shared/web/lang/help/ja.json` | Japanese Help | pending | not run | uncommitted |
| `shared/web/lang/help/zh.json` | Chinese Help | pending | not run | uncommitted |
| `docs/changelog/entries/2026-12-12-prasan-project-conversations.md` | Changelog | pending | not run | uncommitted |
| `docs/CHANGELOG.md` | Built changelog | pending | not run | uncommitted |
| `docs/experiments/experiment-records.md` | Preserve experiments | pending | not run | uncommitted |

## Facts found
- Prasan PR #9 merged; MICE PR #463 remains open and conflicts. Its Help and records are absent from main.
- Existing task prasan-project-context-1212 returned STOP; this is a separate recovery task.

## Done
- Created worktree from fetched origin/main; prior PR untouched.

## Next
1. Restore source and translations, regenerate derived files, preserve raw experiment text; run changed QC and open PR.

## Blocked
- Nothing.
