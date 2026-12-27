# Stop hook does nothing when the chat opens the folder above the repo

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
ETA: 2026-12-27 19:00
Left: Reproduce parent-folder cwd gap in end_guard, fix, add regression test, changelog, run --changed QC, push and open PR
ETA-why: Small scoped change in end_guard.py and check_end_guard.py; CI takes ~10m after push
Queue-reason: waiting for provider capacity
Queue: auto
Tier: normal
Kind: project
Conversation: auto-20261227183325
Lease-until: 2026-12-27 19:18 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 18:35 +0700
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
Committing changes, pushing branch, and opening PR with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: f16a075e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/end_guard.py` | Check main checkout (`mice_system`/`final_proj_mice` or own root) and `.staging` worktrees used this turn when `cwd` is the parent folder; ask once per head | ready | `--changed` QC: `check_end_guard` passed (19/19) | uncommitted |
| `qc/checks/check_end_guard.py` | Added parent-folder regression tests (main checkout, `.staging` used/old/unused, friend repo, `stop_hook_active`) | ready | failed before fix (2 fails in task-34), passed after fix (`--changed` QC) | uncommitted |
| `docs/changelog/entries/2026-12-27-stop-hook-parent-1227.md` | Added fixed changelog entry | ready | `tools/changelog.py build` | uncommitted |
| `docs/CHANGELOG.md` | Rebuilt by `tools/changelog.py build` | ready | built | uncommitted |
| `handoff/tasks/stop-hook-parent-1227.md` | Updated file status, facts, and QC findings | ready | - | this checkpoint |

## Facts found
- tools/end_guard.py check(cwd): git in cwd; the parent folder is not a git repo, so branch is empty and it returns nothing.
- tools/gemini_guard.py main, argv stop: hands the hook input to end_guard.py. Read in code only, not run.
- First `--changed` QC run (`task-75`): 1077 passed, 5 failed in 378.5s:
  - `check_changelog` failed only because the new changelog entry was not committed yet.
  - 4 `check_gemini_guard` assertions failed because `TMP`/`TEMP` on this worker points inside `.local/ai-scratch` inside the git worktree (`git -C tmp` walks up to the real repo). `tools/gemini_guard.py` was not touched.
  - `check_end_guard` passed completely (19/19).

## Done
- Fixed `tools/end_guard.py` to check `_parent_repos(cwd, data)` before falling back to `_check_repo(cwd)` so parent folders work even when nested inside another git repo (like `.local/ai-scratch` temp dirs).
- Added parent-folder regression tests in `qc/checks/check_end_guard.py`.
- Added changelog entry `docs/changelog/entries/2026-12-27-stop-hook-parent-1227.md` and rebuilt `docs/CHANGELOG.md`.

## Next
1. Commit the 5 owned files, push branch, open PR with `auto-merge`, and verify GitHub CI.

## Blocked
- nothing
