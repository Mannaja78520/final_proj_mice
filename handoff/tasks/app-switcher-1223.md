# Every app reaches every other app; check languages and functions

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-23 21:51 +0700
Branch: claude/app-switcher-1223
Last commit: -
Plan: -

## Goal
"Have all the web pages been checked, no bugs, every app linked to every other app (every pair, both directions), and every language and function checked?"

## Requirements and decisions
- 2026-12-23, user in project thread: every app can open every other app (all pairs); check four languages and functions; fix what is broken.
- 2026-12-23, user standing approval: fixes may go to friend repos' main (backup branch first).

## Doing now
Translations filled; next commit, then check functions, then friend apps' way back to the hub.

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
- shared/web/MICE-ui.js TopBar.apps - the "Apps" menu on every page with header.topbar; reads /api/apps on open.
- /app/latest-results/ is installed on one PC only (not in this repo), so it has no menu.
- {} dictionary entries match only inside .statline or [role=status] (MICE-lang.js).

## Done
- Nothing landed yet.

## Next
1. Commit, check functions, friend apps, QC, PR.

## Blocked
- nothing
