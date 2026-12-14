# Use scoped permissions for Gemini CLI dispatch

Owner: gemini
Conversation: 621105b9-b7ae-4322-bb99-c1d1e3925b92
Lease-until: 2026-12-14 12:43 +0700
Status: done
Waiting-for:
Updated: 2026-12-14 12:02 +0700
Branch: codex/gemini-cli-permissions-1214
Last commit: 204ded9d
Plan: -

## Goal
Enable Gemini CLI dispatch without disabling all permissions.

## Requirements and decisions
- 2026-12-14, user chat: fix Gemini CLI permissions and dispatch laptop work under the correct project; retain existing guards and prior local work.

## Doing now
Done — PR #497 updated with denied-command exit-1 handling, lease release on backoff/wait, and changed QC passing.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4d611cf9

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Build changelog | modified | changed QC 683 passed | uncommitted |
| `docs/PLAN.html` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-gemini-scoped-permissions.md` | Change log | added | changed QC 683 passed | uncommitted |
| `docs/plan_state.js` | - | modified | not run | uncommitted |
| `qc/checks/check_ai_completion.py` | Test agy auto-denied exit 1 and backoff lease release | modified | changed QC 683 passed | uncommitted |
| `tools/gemini_dispatch.py` | Scoped CLI permissions; stream stdout/stderr and exit 1 on agy auto-denied | modified | changed QC 683 passed; live agy negative test exit 1 | uncommitted |
| `tools/limitwatch/completion.py` | Release task lease when entering BACKOFF or WAIT | modified | changed QC 683 passed | uncommitted |

## Facts found
- tools/gemini_dispatch.py:63 currently invokes --dangerously-skip-permissions.
- Session-only settings with permissions.allow command(git status) permitted the exact command; whoami was denied in headless mode.
- AGY default mode allowed whoami despite allowlist. accept-edits mode permitted file edit and allowed git status, denied whoami, but the denied invocation exited 0: prevent false success and lease stalls before merge.
- Fixed: `tools/gemini_dispatch.py` streams `agy` stdout/stderr via `run_agy()` and returns exit code 1 when `agy` auto-denies a headless command even if `agy` exits 0.
- Fixed: `tools/limitwatch/completion.py` calls `_requeue_task()` to release the task lease when entering `BACKOFF` or `WAIT` (no worker process running).
- Verified: live `python tools/gemini_dispatch.py` with `MICE_GEMINI_SETTINGS` denying `whoami` returned `EXIT=1` and logged the denial; `python qc/run_qc.py --changed --quiet` passed 683/683 in 67.0s.

## Done
- Created isolated branch and attached worktree from fetched origin/main.
- Merged `origin/main` into `codex/gemini-cli-permissions-1214` and rebuilt `docs/CHANGELOG.md`.
- Implemented `run_agy()` streaming + denial detection in `tools/gemini_dispatch.py`, lease release on `BACKOFF`/`WAIT` in `tools/limitwatch/completion.py`, and tests in `qc/checks/check_ai_completion.py`.
- Ran `python qc/run_qc.py --changed --quiet`: 683 passed, 0 failed.

## Next
- Wait for GitHub `full-qc` + `auto-merge` on PR #497.

## Blocked
- None.
