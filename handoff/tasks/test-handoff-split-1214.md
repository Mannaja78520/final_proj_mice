# Add QC check for handoff split_cmd and planner

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 13:43 +0700
Branch: gemini/test-handoff-split-1214
Last commit: bb80bdad
Plan: -

## Goal
Implement Test Gap #4: add a QC check (`qc/checks/check_handoff_split.py`) for `tools/handoff.py split_cmd` and `tools/limitwatch/planner.py`, verifying that split sub-task branches branch from the parent task branch (with the parent task file) rather than stale `origin/main`.

## Requirements and decisions
- 2026-12-14 (parent agent): Test Gap #4 from `test-gaps-2026-12-14.md` — temp git repo with bare `origin`, fake 3-part planner, verify each part references/has the parent task file and branches from the parent task branch, clean up all temp dirs.
- 2026-12-14 (found during implementation): `Planner.create` previously hardcoded `origin/main` as the base ref; updated `split_cmd` + `Planner.create` to pass and resolve `base` (parent branch on `origin` or local, falling back to `origin/main`).

## Doing now
Done — syncing task file, running final `--changed` QC, committing, pushing, and opening PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bb80bdad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | `check_changelog` 12 ok, 0 failed | uncommitted |
| `docs/changelog/entries/2026-12-14-test-handoff-split-1214.md` | Changelog entry | added | `check_changelog` 12 ok, 0 failed | uncommitted |
| `docs/systems/agents.md` | Rebuilt systems header | modified | `systems.py build` | uncommitted |
| `docs/systems/ai-watch.md` | Rebuilt systems header | modified | `systems.py build` | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | Registered `check_handoff_split.py` docstring | modified | `systems.py build` | uncommitted |
| `qc/checks/check_handoff_split.py` | New QC check for `split_cmd` + `Planner.create` branching from parent branch | added | `check_handoff_split` 15 ok, 0 failed | uncommitted |
| `tools/handoff.py` | Pass parent task branch as `base` to `planner.create` in `split_cmd` | modified | `run_qc.py --changed` | uncommitted |
| `tools/limitwatch/planner.py` | Support `base` branch in `Planner.create` (falling back to `origin/main`) | modified | `run_qc.py --changed` | uncommitted |

## Facts found
- `tools/handoff.py:464-502` (`split_cmd`) had 0% coverage and previously called `planner.create(a.name, parts)` without a base branch.
- `tools/limitwatch/planner.py:119` (`Planner.create`) hardcoded `origin/main` as the start ref, which caused sub-task branches to miss the parent task file when the parent task was on an unmerged branch.

## Done
- Added `qc/checks/check_handoff_split.py` testing `split_cmd` + `Planner.create` in a temp git repo with bare `origin` and fake 3-part planner (15/15 assertions passing).
- Fixed `split_cmd` and `Planner.create` to branch from the parent task branch (falling back to `origin/main`).
- Rebuilt `docs/systems/` and `docs/CHANGELOG.md`.

## Next
1. Run `python qc/run_qc.py --changed --quiet`, commit, push, open PR with `auto-merge` label, and remove worktree.

## Blocked
- nothing
