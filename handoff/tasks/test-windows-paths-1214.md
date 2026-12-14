# Add QC check for Windows kill_tree and installer dry-run

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 13:42 +0700
Branch: gemini/test-windows-paths-1214
Last commit: bb80bdad
Plan: -

## Goal
Implement Test Gap #6 from `C:\Users\manma\Downloads\test-gaps-2026-12-14.md`: guard `children.kill_tree` against missing `proc.pid` (`AttributeError`) and add a Windows-paths QC check (`qc/checks/check_windows_paths.py`, marked `windowsOnly`) testing `children.kill_tree` on a real spawned process + dummy object without `pid`, and `tools/install_MICE.py --dry-run`.

## Requirements and decisions
- 2026-12-14 (parent agent): Do ONLY Gap #6 in this PR so each PR is one narrow change.
- 2026-12-14 (parent agent): Fix `AttributeError` guard in `main_python/children.py` `kill_tree` when `proc.pid` is missing; add `qc/checks/check_windows_paths.py` registered in `qc/data/qc_speed.json` (`windowsOnly`) and `docs/systems.json` (`installer` checks).

## Doing now
Committing, pushing, and opening PR with `auto-merge` label.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bb80bdad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | Rebuilt by `python tools/changelog.py build` | modified | `--changed` QC 323/323 | uncommitted |
| `docs/changelog/entries/2026-12-14-test-windows-paths.md` | Changelog entry | added | `--changed` QC 323/323 | uncommitted |
| `docs/systems.json` | Add `check_windows_paths` to `installer` checks | modified | `--changed` QC 323/323 | uncommitted |
| `docs/systems/hub.md` | Rebuilt by `python tools/systems.py build` | modified | `--changed` QC 323/323 | uncommitted |
| `docs/systems/installer.md` | Rebuilt by `python tools/systems.py build` | modified | `--changed` QC 323/323 | uncommitted |
| `docs/systems/motion-smooth.md` | Rebuilt by `python tools/systems.py build` | modified | `--changed` QC 323/323 | uncommitted |
| `docs/systems/qc.md` | Rebuilt by `python tools/systems.py build` | modified | `--changed` QC 323/323 | uncommitted |
| `main_python/children.py` | Guard `proc.pid` with `getattr` in `kill_tree` (Windows + POSIX) | modified | `--changed` QC 323/323 | uncommitted |
| `qc/checks/check_windows_paths.py` | New QC check for `kill_tree` (real process + pidless dummy) and `install_MICE.py --dry-run` | added | `--changed` QC 323/323 | uncommitted |
| `qc/data/qc_speed.json` | Add `check_windows_paths` to `windowsOnly` | modified | `--changed` QC 323/323 | uncommitted |

## Facts found
- `main_python/children.py:94-99` accessed `proc.pid` directly in `kill_tree` (`taskkill` on Windows, `os.killpg` on POSIX), raising `AttributeError` for dummy objects without `pid`.
- `tools/install_MICE.py:36,53` + `tools/installer/runner.py:53-58` implement `--dry-run`, which prints `Install plan` + numbered steps and creates no directory or log file.
- `config/install.json:16` uses `python_env` (not `python`) as the step name.

## Done
- Fixed `AttributeError` guard in `main_python/children.py` `kill_tree`.
- Added `qc/checks/check_windows_paths.py` and registered it in `qc/data/qc_speed.json` (`windowsOnly`) and `docs/systems.json`.
- Rebuilt `docs/systems/` and `docs/CHANGELOG.md`.
- Verified `python qc/run_qc.py --only check_windows_paths` passes 17/17 in 1.2s and `python qc/run_qc.py --changed --quiet` passes 323/323 in 31.3s.

## Next
1. Finish `python qc/run_qc.py --changed --quiet`, set `Status: done`, sync handoff, commit, push, open PR, and add `auto-merge` label.

## Blocked
- nothing
