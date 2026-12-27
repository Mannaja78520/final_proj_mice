# Stop hook does nothing when the chat opens the folder above the repo

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: waiting for provider capacity
Queue: auto
Tier: normal
Kind: project
Conversation: auto-20261227183325
Lease-until: 2026-12-27 19:18 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 18:33 +0700
Branch: claude/stop-hook-parent-1227
Last commit: -
Plan: -

## Goal
A chat opened at the folder above the repo (E:/final_proj/MICE) must be warned about unpushed commits, the same as a chat opened in the repo.

## Requirements and decisions
- 2026-12-27, user (project thread): asked whether work splitting and Claude hooks are working well. 2026-12-27, project coordinator (not the user): hand both fixes found by that check to Codex.
- Acceptance: with cwd = parent folder, commits that exist only on this PC (main checkout or a .staging worktree this turn used) are reported once; friend repos stay ignored; no endless loop; regression check fails without the fix; changelog entry; local --changed QC green.
- This is a safety guard: only make it catch more, never remove or loosen a rule.

## Doing now
Not started.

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
- tools/end_guard.py check(cwd): git in cwd; the parent folder is not a git repo, so branch is empty and it returns nothing.
- tools/gemini_guard.py main, argv stop: hands the hook input to end_guard.py. Read in code only, not run.

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. Reproduce with a test that feeds end_guard a parent-folder cwd.

## Blocked
- nothing
