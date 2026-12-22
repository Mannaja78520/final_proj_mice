## Find the subsystem first (A26-76, user 2026-09-21)

Before reading code: `python tools/systems.py which <file>` (or `docs/systems/README.md`), read that ONE header in `docs/systems/`, stay in its files and run the checks it lists. New file or system: add it to `docs/systems.json`, then `python tools/systems.py build` (`check_systems` fails on unowned files or stale headers).

## Code map: look up, do not browse (user 2026-12-10)

Find code with python tools/systems.py find <words>. Read the relevant section; deterministic lookups can use scripts directly or any simple-tier worker. New .py/.js files require a purpose comment/docstring; update systems.json/build for ownership changes.

## Tests, locks and packages (user 2026-12-10)

- Destructive/migratory regression tests use isolated disposable data, folder/database and free port so live data is safe. Authorized real migrations may operate on intended data with recoverability appropriate to risk. Routine edits need no duplicate fixtures.
- Each app header has ## Do not change without the user. Existing explicit authorization covering the listed change is sufficient; ask only for genuinely new consequential scope.
- Package versions: `requirements.lock` holds the tested versions and the installer installs them exactly. To upgrade, freeze on a PC where QC passes (`python tools/installer/lockfile.py freeze`), commit the lock. `lockfile.py check` says whether a PC matches.

## How to read (tokens are paid; user 2026-09-22, A26-93)

- `rg` the name, then read 40-100 lines around the hit. Never a whole file over 300 lines (`main.py` is ~38k tokens; one function is ~1k).
- Never re-read a file already read or just edited. Start from `## Facts found` / evidence pointers; reopen only the needed class or method when inputs, settings, or dependencies changed, a check failed, final-diff inspection requires it, or new evidence conflicts.
- Logs: print the failing line only (tail / grep), never the full run.
- Moving code: write a script that moves exact lines; do not retype it.
- Before a trial: state hypothesis, fixed inputs, evaluation/time budget, and stop rule. Reuse cached evidence; retain failures and regressions; negligible gains (< 2%) end that experimental approach rather than starting another sweep. A failed delivery/repair is governed by shared Completion and recovery, not this optimization threshold.
- Recurring prompts (only when authorized) point to the current task and next action; the latest human scope wins over stale automation text and does not authorize creating or restarting automations.
