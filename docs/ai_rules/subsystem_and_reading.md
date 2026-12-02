## Find the subsystem first (A26-76, user 2026-09-21)

Before reading code: `python tools/systems.py which <file>` (or open `docs/systems/README.md`) and read that ONE header in `docs/systems/`. Stay in that system's files; its header lists the checks to run. New file or system: add it to `docs/systems.json`, then `python tools/systems.py build` (`check_systems` fails on unowned files or stale headers).

## How to read (tokens are paid; user 2026-09-22, A26-93)

- `python tools/systems.py which <file>` -> read that ONE header first.
- `rg` the name, then read 40-100 lines around the hit. Never a whole file over 300 lines (`main.py` is ~38k tokens; one function is ~1k).
- Never re-read a file already read or just edited. Start from `## Facts found` / evidence pointers; reopen only the needed class or method when inputs, settings, or dependencies changed, a check failed, final-diff inspection requires it, or new evidence conflicts.
- Logs: print the failing line only (tail / grep), never the full run.
- Moving code: write a script that moves exact lines; do not retype it.
- Before a trial: state hypothesis, fixed inputs, evaluation/time budget, and stop rule. Reuse cached evidence; retain failures and regressions; negligible gains (< 2%) end that approach rather than starting another sweep.
- Recurring prompts, when authorized, point to the current task and next action; latest human scope overrides stale automation text and does not authorize creating or restarting automations.
