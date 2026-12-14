# Verify and test lab_test_api catalog in exe DATA layout

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 13:42 +0700
Branch: gemini/test-lab-test-api-1214
Last commit: bb80bdad
Plan: -

## Goal
Verify and test `main_python/lab_test_api.py` + `MiceHub.spec` + `apps/lab-test` in the exe `DATA` layout (Test Gap #7 from `test-gaps-2026-12-14.md`), fix any real bug where `DATA` is separate from bundled `APP_ROOT`, and add a QC check (`qc/checks/check_lab_test_api.py`).

## Requirements and decisions
- 2026-12-14 (parent agent): Test Gap #7 — verify if `LabTestCatalog(_hub.DATA)` fails in `MiceHub.exe` when `DATA` is next to the exe and `config/lab_tests.d` + `tools/lab_noncam.py` are bundled elsewhere; fix cleanly if real, add QC check, register in `docs/systems.json`, rebuild systems + changelog, run `qc/run_qc.py --changed --quiet`, open PR with `auto-merge`.

## Doing now
Running `python qc/run_qc.py --changed --quiet` before syncing, committing, pushing, and opening PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bb80bdad

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `MICEHub.spec` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | `tools/changelog.py build` | uncommitted |
| `docs/changelog/entries/2026-12-14-lab-test-exe-data.md` | Changelog entry for the fix and QC check | added | `tools/changelog.py build` | uncommitted |
| `docs/systems.json` | Register `check_lab_test_api` under `hub-apps` | modified | `tools/systems.py build` | uncommitted |
| `docs/systems/bench.md` | - | modified | not run | uncommitted |
| `docs/systems/hub-apps.md` | Rebuilt system header | modified | `tools/systems.py build` | uncommitted |
| `docs/systems/hub.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `main_python/build_stamp.py` | Cover `tools/lab_noncam.py` and `tools/lab_tests` in `AREAS` | modified | pending | uncommitted |
| `main_python/hub_api_apps.py` | Use `_lab_catalog()` passing `_hub.DATA`, `_hub._ROOTS`, and `_hub.asset("config", "lab_tests.d")` | modified | `check_lab_test_api` 9/9 passed | uncommitted |
| `main_python/lab_test_api.py` | Support `asset_root` and `roots` fallback in `LabTestCatalog`, resolve `cwd` across roots, avoid spawning `MiceHub.exe` when frozen | modified | `check_lab_test_api` 9/9 passed | uncommitted |
| `qc/checks/check_lab_test_api.py` | New QC check for fake exe `DATA` layout, `noncam.json` load & dry_run, allowlist blocking, frozen python resolution, and `MiceHub.spec` | added | `check_lab_test_api` 9/9 passed | uncommitted |

## Facts found
- `main_python/hub_api_apps.py:80,91` passed only `_hub.DATA` to `LabTestCatalog`, whereas in frozen `MiceHub.exe` (`main_python/main.py:80-92`) `DATA` is next to the exe and `config/lab_tests.d` is bundled in `sys._MEIPASS`.
- `MiceHub.spec:71-72` did not bundle `tools/lab_noncam.py` or `tools/lab_tests/`, and `LabTestCatalog.build_argv` used `sys.executable` even when frozen (`MiceHub.exe`).
- Both bugs were real and are now fixed and covered by `qc/checks/check_lab_test_api.py`.

## Done
- Fixed `main_python/lab_test_api.py`, `main_python/hub_api_apps.py`, and `MiceHub.spec`.
- Added `qc/checks/check_lab_test_api.py` (9/9 ok in 0.5s).
- Registered in `docs/systems.json` and rebuilt `docs/systems/` and `docs/CHANGELOG.md`.

## Next
1. Finish `python qc/run_qc.py --changed --quiet`, `python tools/handoff.py sync test-lab-test-api-1214`, commit, push, open PR, and label `auto-merge`.

## Blocked
- nothing
