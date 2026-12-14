# Deduplicate shared Python helpers in main_python and limitwatch

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation: 245ad1af-df00-4a22-a61d-bfadb8bb1bee
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-15 00:06 +0700
Branch: gemini/dedup-shared-helpers-1214
Last commit: 003a6a71
Plan: -

## Goal
Find and deduplicate duplicated Python helper functions across `main_python/` and `tools/limitwatch/` without breaking standalone imports or safety guards (user 2026-12-14: "ดูด้วยว่ามี function ซ้ำไมแล้วแก้ให้หน่อย").

## Requirements and decisions
- 2026-12-14 (user): deduplicate duplicate helper functions without repeating already-merged work; keep safety guards (`tools/gemini_guard.py`, `tools/git_guard.py`) untouched unless explicitly approved.
- Internal-only refactor: no user-visible UI change, so no Help update required.

## Doing now
Committing, pushing `gemini/dedup-shared-helpers-1214`, and opening PR with `auto-merge`.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: b4b5a6c6

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | pending | uncommitted |
| `docs/changelog/entries/2026-12-15-dedup-shared-helpers-1214.md` | Changelog entry | added | pending | uncommitted |
| `main_python/app_modes.py` | Export string-safe `strip_jsonc`/`load_jsonc` (alias `_load_jsonc`) | modified | pending | uncommitted |
| `main_python/cam_caps.py` | Reuse `app_modes.load_jsonc` | modified | pending | uncommitted |
| `main_python/cam_liveness.py` | Reuse `app_modes.load_jsonc` | modified | pending | uncommitted |
| `main_python/photo_mode.py` | Reuse `app_modes.load_jsonc` | modified | pending | uncommitted |
| `tools/limitwatch/calibration.py` | Reuse `quota.expand_home` | modified | pending | uncommitted |
| `tools/limitwatch/quota.py` | Export shared `expand_home` | modified | pending | uncommitted |
| `tools/limitwatch/watcher.py` | Reuse `quota.expand_home` | modified | pending | uncommitted |

## Facts found
- AST scan across `main_python/`, `apps/`, `tools/` found 6 exact duplicate Python functions (>=6 lines across different files), plus 2 additional `_load_jsonc` copies in `main_python/cam_caps.py` and `main_python/cam_liveness.py` and 1 more `_expand` in `tools/limitwatch/watcher.py`.
- `tools/gemini_guard.py:full_access` and `tools/git_guard.py:full_access` are intentionally left untouched (standalone hook safety guards).

## Done
- Centralized `load_jsonc` (4 copies -> 1 string-safe helper in `main_python/app_modes.py`) and `expand_home` (3 copies -> 1 helper in `tools/limitwatch/quota.py`).
- Added changelog entry `docs/changelog/entries/2026-12-15-dedup-shared-helpers-1214.md` and rebuilt `docs/CHANGELOG.md`.
- Verified: `python qc/run_qc.py --changed --quiet` -> 1592/0 code checks passed (only placeholder changelog failed), then filled/staged changelog and `python qc/run_qc.py --quiet check_changelog` -> **12 passed, 0 failed (0.9s)**.

## Next
1. Finish `python qc/run_qc.py --changed --quiet`, sync handoff, commit, push, open PR with `auto-merge`, and release lease.

## Blocked
- nothing
