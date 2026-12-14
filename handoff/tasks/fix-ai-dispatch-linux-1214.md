# Mock agy binary in check_ai_dispatch for Linux CI

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 14:44 +0700
Branch: gemini/fix-ai-dispatch-linux-1214
Last commit: c2e88292
Plan: -

## Goal
Fix `qc/checks/check_ai_dispatch.py` on `origin/main` which crashed on Linux CI (`PR #497` `linux (3)`) with `FileNotFoundError: [Errno 2] No such file or directory: 'agy'`.

## Requirements and decisions
- 2026-12-14 (parent task): Mock/stub the `agy` executable in a temp dir on `PATH` and support `subprocess.Popen` mocking so `check_ai_dispatch.py` never requires a real `agy` binary on Linux CI.

## Doing now
Done; syncing handoff, committing, pushing, opening PR with `auto-merge`, and cleaning up worktree.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: c2e88292

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | `python qc/run_qc.py --changed --quiet` (88 passed, 0 failed) | uncommitted |
| `docs/changelog/entries/2026-12-14-fix-ai-dispatch-linux-1214.md` | Changelog entry | added | `python qc/run_qc.py --changed --quiet` (88 passed, 0 failed) | uncommitted |
| `docs/systems/motion-smooth.md` | Rebuilt system header via `systems.py build` | modified | `python qc/run_qc.py --changed --quiet` (88 passed, 0 failed) | uncommitted |
| `docs/systems/qc.md` | Rebuilt system header via `systems.py build` | modified | `python qc/run_qc.py --changed --quiet` (88 passed, 0 failed) | uncommitted |
| `qc/checks/check_ai_dispatch.py` | Add temp PATH stub for `agy` and mock `subprocess.Popen` alongside `subprocess.run` | modified | `python qc/run_qc.py --changed --quiet` (88 passed, 0 failed) | uncommitted |

## Facts found
- `PR #497` switched `tools/gemini_dispatch.py` from `subprocess.run(..., shell=True)` to `run_agy()` using `subprocess.Popen(..., shell=False)`.
- `qc/checks/check_ai_dispatch.py` only mocked `gemini.subprocess.run` and did not put a stub `agy` on `PATH` or mock `subprocess.Popen`, causing `FileNotFoundError: 'agy'` on Linux CI.

## Done
- Updated `qc/checks/check_ai_dispatch.py` to create a temp `bin` directory with `agy` / `agy.cmd` on `PATH` and mock both `subprocess.run` and `subprocess.Popen`.
- Added changelog entry and rebuilt `docs/CHANGELOG.md`, and rebuilt `docs/systems/` headers.
- Verified with `python qc/run_qc.py --changed --quiet` (88 passed, 0 failed in 17.1s).

## Next
1. Merge PR on GitHub when `full-qc` passes (`auto-merge` enabled).

## Blocked
- nothing
