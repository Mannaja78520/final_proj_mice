## Find the subsystem first (A26-76, user 2026-09-21)

Before reading code: `python tools/systems.py which <file>` (or open `docs/systems/README.md`) and read that ONE header in `docs/systems/`. Stay in that system's files; its header lists the checks to run. New file or system: add it to `docs/systems.json`, then `python tools/systems.py build` (`check_systems` fails on unowned files or stale headers).

## Code map: look up, do not browse (user 2026-12-10)

Each header in `docs/systems/` lists every file with a one-line purpose and its classes (generated, so `check_systems` fails when it is stale). To find where something lives: `python tools/systems.py find <words>` (path + purpose lines, tiny output), then read ONLY the one header or file section you need; never open `docs/systems/qc.md`-size headers whole (use `rg`/`find`). Read/find/status jobs go to Haiku (`--tier simple`). A new `.py`/`.js` file needs a first docstring/comment line saying what it does; after adding, moving or re-describing files run `python tools/systems.py build`.

## Tests, locks and packages (user 2026-12-10)

- Tests that delete, move or migrate data (a registered face, a store version) use a temporary folder/database and their own free port, removed at the end; never the real folders or a running app's data (`check_test_isolation`). Do not change test data while a person is trying the app.
- Each app header has `## Do not change without the user`: whatever is listed there needs the user's word first. Empty = everything editable. Check it when you open an app.
- Package versions: `requirements.lock` holds the tested versions and the installer installs them exactly. To upgrade, freeze on a PC where QC passes (`python tools/installer/lockfile.py freeze`), commit the lock. `lockfile.py check` says whether a PC matches.

## How to read (tokens are paid; user 2026-09-22, A26-93)

- `python tools/systems.py which <file>` -> read that ONE header first.
- `rg` the name, then read 40-100 lines around the hit. Never a whole file over 300 lines (`main.py` is ~38k tokens; one function is ~1k).
- Never re-read a file already read or just edited. Start from `## Facts found` / evidence pointers; reopen only the needed class or method when inputs, settings, or dependencies changed, a check failed, final-diff inspection requires it, or new evidence conflicts.
- Logs: print the failing line only (tail / grep), never the full run.
- Moving code: write a script that moves exact lines; do not retype it.
- Before a trial: state hypothesis, fixed inputs, evaluation/time budget, and stop rule. Reuse cached evidence; retain failures and regressions; negligible gains (< 2%) end that approach rather than starting another sweep.
- Recurring prompts, when authorized, point to the current task and next action; latest human scope overrides stale automation text and does not authorize creating or restarting automations.
