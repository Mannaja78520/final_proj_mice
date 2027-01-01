# Fix phone and label bugs on our web pages, keep the old look

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 12:10 +0700
Branch: claude/ui-bugs-0101
Last commit: -
Plan: -

## Goal
Fix bugs on our own web pages and keep the old look (user 2026-12-31: other parts first, old look is better).

## Requirements and decisions
- 2026-12-31, project thread: only our apps, never friend apps; keep the old look.
- Hardcoded Thai text is another task (web-lang-mix, PR 766); not touched here.

## Doing now
QC, then PR.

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
- Studio bottom bar covering the sliders in a full-page picture is the fixed Stop bar, not a bug.
- Language menu showing English with Thai text: not reproduced on studio, help, home.

## Done
- Fixes applied, checked in Edge at 390 and 1280 px with the demo hub.

## Next
1. python qc/run_qc.py --changed --quiet --jobs 2, push, open PR.

## Blocked
- nothing
