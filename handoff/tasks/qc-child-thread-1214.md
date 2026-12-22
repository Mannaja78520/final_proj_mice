# Isolate QC fake child processes

Owner: gemini
Queue: auto
Kind: project
Tier: normal
Conversation: send-202612222035
Lease-until: 2026-12-22 21:22 +0700
Status: doing
Waiting-for:
Updated: 2026-12-22 20:37 +0700
Branch: codex/qc-child-thread-1214
Last commit: d1f14ea7
Plan: -

## Goal
Fix the repeated QC background-thread exception and make such failures visible to QC.

## Requirements and decisions
- User 2026-12-14: continue cloud-board-1213; its handoff requires this separate narrow task and session.
- Never assign a fake PID that Windows cleanup could target. Preserve existing experiment records.

## Doing now
PR #603 opened with `auto-merge`. Merged `origin/main` (`b8b890ef`) to resolve conflicts: kept `origin/main`'s already-landed `children.CHILDREN` isolation in `qc/checks/check_voice_helper.py` and retained our `qc/lib/qc.py` `threading.excepthook` error capture + `qc/checks/check_qc_thread_errors.py`. Next: commit merge, re-verify targeted checks, push, and monitor PR #603 CI to merge.

## File status
Baseline: 4ace240d (merged `origin/main` `b8b890ef`)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/qc-child-thread-1214.md` | Separate QC task + findings | updated | - | uncommitted |
| `qc/checks/check_voice_helper.py` | Kept `origin/main` isolation of `children.CHILDREN` | merged | pending post-merge check | merge |
| `qc/lib/qc.py` | Fail `run_check` on unhandled background-thread exceptions | edited | `check_qc_thread_errors` 8/0 (pre-merge) | `a4149988` |
| `qc/checks/check_qc_thread_errors.py` | Regression check for `run_check` thread exception capture | added | `check_qc_thread_errors` 8/0 (pre-merge) | `a4149988` |
| `docs/systems/qc.md` | Rebuilt file count & entry for `check_qc_thread_errors.py` | rebuilt | pending post-merge `check_systems` | merge |
| `docs/changelog/entries/2026-12-22-qc-child-thread-1214.md` | Updated change-log entry | updated | pending post-merge `check_changelog` | merge |
| `docs/CHANGELOG.md` | Rebuilt changelog index | rebuilt | pending post-merge `check_changelog` | merge |

## Facts found
- Cloud-board PR #485: three changed-QC runs reported 936/0 but printed AttributeError for a fake Process with no pid in main_python/children.py:94. Original traceback unavailable.
- Reproduced directly on `codex/qc-child-thread-1214` (2026-12-22): `python qc/run_qc.py --only check_voice_helper` printed `Exception in thread Thread-29 (one): ... File "main_python/children.py", line 94, in kill_tree ... AttributeError: 'Process' object has no attribute 'pid'` and exited 0 (`QC PASS  22 passed, 0 failed in 50.8s`).
- Cause chain: `_check_expired_start` spawns fake `Process` with no `pid` and `returncode = None`; `VoiceHelper.start()` calls `children.CHILDREN.adopt("voice helper", self._proc)`; later `F.start_hub()` calls `main.main()` -> `install_stop_hooks()` -> `atexit.register(lambda: children_stay() or children.CHILDREN.stop_all())`. On worker exit, `stop_all()` runs `kill_tree()` on a daemon thread and crashes on `proc.pid`.
- Post-fix verification (2026-12-22):
  - `python qc/run_qc.py --only check_voice_helper --quiet`: `QC PASS  24 passed, 0 failed in 44.9s` (zero `AttributeError` thread tracebacks).
  - `python qc/run_qc.py --only check_qc_thread_errors --quiet`: `QC PASS  8 passed, 0 failed in 0.8s`.
  - `python qc/run_qc.py --only check_systems --quiet`: `QC PASS  20 passed, 0 failed in 30.0s`.
- `run_qc.py` auto-ran `build_web.py` and dirtied 8 unrelated web files; restored with `git checkout --`. `systems.py build` only changed content in `docs/systems/qc.md` (+2/-1).
- Cloud-board branch has unrelated dirty generated files; leave that worktree untouched.

## Done
- Created separate branch from fetched origin/main and this task.

## Next
1. Claim task in a fresh session, inspect subsystem rules and isolate fake child registration.
2. Make background-thread failures observable without weakening assertions; verify with scoped checks and record evidence.
3. Deliver fix separately, then resume cloud-board-1213 after it is available.

## Blocked
- Nothing known.
