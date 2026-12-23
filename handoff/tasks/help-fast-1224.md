# help-fast-1224

Owner: claude
Conversation: -
Lease-until: -
Status: doing
Waiting-for: -
Updated: 2026-12-24 05:43 +0700
Branch: claude/help-fast-1224
Last commit: -
Tier: normal
Plan: -

## Goal

The Help page shows its text at once. Before, it stayed empty for 4.6 s (measured, Thai and English, 390 and 1280 px).

## Doing now

1. `main_python/main.py`, `main_python/hub_api_help.py`: Help reads which programs are installed and does not ask each one for its address.
2. `qc/checks/check_app_help.py`: a test that fails when Help asks the programs live again (proved: 1 failure without the fix).
3. `main_python/web/help/` and `shared/web/lang/help/`: flaws the look review found (Thai buttons in every language, dots on the card border, empty holes between cards).
4. Checked by: `check_app_help`, the other `check_help_*`, a browser run in 4 languages at 360, 390 and 1280 px, then `run_qc.py --changed`.

## Requirements and decisions

- 2026-12-24 user: every AI must really look at the web page after changing it; finish all open work.

## Next step

`run_qc.py --changed`, push, PR.
