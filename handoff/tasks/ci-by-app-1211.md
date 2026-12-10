# CI per app: measure, coverage, fix flaky Studio USB checks

Owner: claude
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA37Jj9Dqum9C2qpVzK7Af7WV
Lease-until: 2026-12-11 01:55 +0700
Status: doing
Updated: 2026-12-11 01:10 +0700
Branch: claude/ci-by-app-1211
Last commit: c5b77962
Plan: none

## Goal
user 2026-12-11: after the app repo split, are CI/QC per app faster and smaller? Make CI cover everything. Measure, report path-aware selection, coverage table, fix random red browser checks.

## Doing now
Push and open the PR; read its GitHub run for the after-change times.

## File status
Baseline: c5b77962

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `nong/main_python_set_nong/web/app_parts/robot_link.js` (+ built app.js, app.legacy.js) | late port list cannot wipe the pick | done | check_studio_rs485_dongle, sabotage caught | pushed |
| `qc/checks/check_studio_rs485_dongle.py` | holds the older listing back | done | sabotage caught | pushed |
| `main_python/main.py` | --alone obeys --no-browser / MICE_NO_BROWSER | done | check_no_visible_browser, sabotage caught | this checkpoint |
| `qc/run_qc.py`, `qc/lib/nopop_guard.py`, `qc/lib/nopop/sitecustomize.py`, `qc/checks/check_no_visible_browser.py` | no child may open a tab or file | done | sabotage 2 of 2 | this checkpoint |
| `qc/lib/fw_cache.py`, `qc/checks/check_build_split.py`, `check_firmware_build.py`, `check_fw_cache.py` | one shared pio runner with object cache | done | 86 passed, sabotage caught | this checkpoint |
| `.github/workflows/full-qc.yml` | pio cache key covers all build inputs | done | check_fw_cache, sabotage caught | this checkpoint |
| `qc/checks/check_studio_escape.py` | follows the renamed list builder | done | check passes | this checkpoint |
| `docs/` (changelog, systems, experiment record) | records | done | check_changelog, check_systems | this checkpoint |

## Facts found
- loadPorts: two overlapping calls; the older answer drew last and wiped the picked COM port.
- qc.py's webbrowser stub did not reach child processes; `--alone` ignored a quiet start.
- Shard balance by measured times gains under 2% (model): not changed.
- check_health_fast is red on this PC (0.9-1.0 s, a subprocess in resource_hardware.snapshot), untouched here, green on GitHub.
- A `handoff.py claim` without MICE_NO_AUTO_WATCH=1 starts the AI watcher.

## Done
- Flaky fix, quiet QC, firmware cache; numbers in docs/experiments/experiment-records.md (2026-12-11).

## Next
1. Read the PR's Full QC times; red = fix.

## Blocked
- nothing
