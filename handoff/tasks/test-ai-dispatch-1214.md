# Add QC check for codex_dispatch and gemini_dispatch

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 13:33 +0700
Branch: gemini/test-ai-dispatch-1214
Last commit: bb80bdad
Plan: -

## Goal
Implement Test Gap #5: add `qc/checks/check_ai_dispatch.py` for `tools/codex_dispatch.py` and `tools/gemini_dispatch.py`.

## Requirements and decisions
- 2026-12-14 (parent task): Test `codex_dispatch.py` with isolated temp `HOME`/`USERPROFILE` and fake `~/.codex/state_5.sqlite` verifying only target row is flipped and backup is created.
- 2026-12-14 (parent task + origin/main check): `tools/gemini_dispatch.py` on `origin/main` does not yet catch permission denial with exit 0; PR #497 (open) modifies `tools/gemini_dispatch.py` to fix that. To avoid conflicting with PR #497 and keep `origin/main` green, `check_ai_dispatch.py` tests `resolve_model_effort`, `--log`/`--log.err` capture, quote escaping, stdin `-` prompt handling, and non-zero exit propagation cleanly.

## Doing now
Finishing QC verification and opening PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bb80bdad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | check_changelog | uncommitted |
| `docs/changelog/entries/2026-12-14-test-ai-dispatch-1214.md` | Changelog entry for new QC check | added | check_changelog | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_dispatch.py` | New QC check for codex_dispatch and gemini_dispatch | added | check_ai_dispatch 16 ok, 0 failed | uncommitted |

## Facts found
- `tools/codex_dispatch.py:19-20`: uses `os.path.expanduser("~/.codex")` for `HOME` and `DB`, and `session_index.jsonl` must exist before `flip()`.
- `tools/gemini_dispatch.py:62-65`: opens `--log` and `--log.err` without `with`, and on `origin/main` returns `subprocess.run(...).returncode` directly (PR #497 is open to add denial-with-exit-0 handling).

## Done
- Added `qc/checks/check_ai_dispatch.py` (16/16 assertions passing in `check_ai_dispatch`).
- Rebuilt `docs/systems/` and `docs/CHANGELOG.md`.

## Next
1. Verify `python qc/run_qc.py --changed --quiet` passes, sync handoff, commit, push, open PR with `auto-merge`, and remove worktree.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
