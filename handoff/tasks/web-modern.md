# Prettier shared look for app pages

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2026-12-31 19:32 +0700
Status: doing
Waiting-for:
Updated: 2026-12-31 18:47 +0700
Branch: claude/web-modern-1231
Last commit: -
Plan: -

## Goal
User 2026-12-31 (project thread): the app pages are not pretty; make every page prettier, more modern, with more playful touches, light and dark. Plain HTML/CSS/JS, no new framework. Show one redesigned page early.

## Requirements and decisions
- 2026-12-31 user: rewrite only where it reduces code or cost; show before/after numbers.
- 2026-12-31 coordinator: build on the existing shared style and themes, no new one; one app per PR; before/after screenshots; no real camera.
- Out of scope: guest redirect, Apps Script page, apps/faces/enroll.html (other threads); mixed-language and blank pages (tasks web-lang-mix, web-empty-states).

## Doing now
shared/web/MICE.css: one block for hub pages only (body.page): header panel, card and button feedback, calmer side tabs, tidy phone tabs, short card entrance. No new colours, ids or classes. firmware/tools/gen_tables.py leaves that block out of the board copy (flash is tight).
Check: demo-hub screenshots 390 and 1280, web_look review, qc --changed.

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
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
