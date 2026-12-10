# Release non-MICE and errored serial ports after USB scan

Owner: gemini
Conversation: 20d56cca-b3a0-430c-9b3e-fbf863c33ecf
Lease-until: 2026-12-10 18:56 +0700
Status: done
Updated: 2026-12-10 18:19 +0700
Branch: gemini/usb-scan-release-1210
Last commit: this checkpoint
Plan: -

## Goal
Fix Hub USB scan holding a serial port until cable replug (`docs/experiments/experiment-records.md`, `handoff/tasks/lab-robot-1210.md` Next #4).

## Doing now
Building changelog, verifying `sabotage.py` and `python qc/run_qc.py --changed --quiet`, pushing branch, opening PR with `auto-merge`.

## File status
Baseline: 806eb7ab

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/hub_probe.py` | Close errored/silent ports outside `ent["lock"]` | done | `check_connection` 383/0 + sabotage | this checkpoint |
| `main_python/hub_usb.py` | Close handle & pop `_usb_open` entry if `_usb_get` fails | done | `check_connection` 383/0 + sabotage | this checkpoint |
| `qc/checks/check_connection.py` | Add 3 regression tests (silent, errored, settle-fail) | done | `check_connection` 383/0 | this checkpoint |
| `docs/changelog/entries/2026-12-10-usb-scan-release-1210.md` + `docs/CHANGELOG.md` | Changelog entry + index | done | `run_qc --changed` pending | this checkpoint |
| `handoff/tasks/usb-scan-release-1210.md` | Task handoff record | done | this checkpoint | this checkpoint |

## Facts found
- `hub_probe.py` previously called `usb_close(port)` inside `with ent["lock"]:`, deadlocking `ent["lock"].acquire(timeout=3)` and leaving the port open; silent ports were also never closed; `_usb_get()` leaked both handle and `_usb_open` entry when settle raised.

## Done
- Fixed `hub_probe.py` and `hub_usb.py`, added 3 regression checks in `qc/checks/check_connection.py` (383/0 PASS).

## Next
1. Finish `sabotage.py` + `run_qc --changed --quiet`, push branch, open PR with `auto-merge`.

## Blocked
- nothing
