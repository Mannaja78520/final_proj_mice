# help-fast-1224

Owner: claude
Status: doing
Updated: 2026-12-24 05:43 +0700
Branch: claude/help-fast-1224
Last commit: ccbb9e7f
Plan:
Tier: normal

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

## Plan review
- Round 1, claude: APPROVE
  - 1. No wrong assumption in the speed fix. `available()` uses only `folder` and `installed`, and `partner_launch.live()` changes only `open` and `api` (`partner_launch.py:195-223`). All other `read_partners()` callers keep the live default, and I found no fake that breaks.
  - 2. Missing test, small: `check_app_help.py:167` uses a fake hub, so it proves only that Help passes `live=False`. If `main.read_partners` (`main.py:319`) stops obeying `live=False`, the 4.6 s wait returns and the check stays green. Count `partner_launch.live` calls during a real GET of `/api/help/apps`, as `check_gacha_ui.py:136-148` does.
  - 3. Missing test, small: nothing in `qc/` checks the "Previous topic" / "Next topic" labels. `check_help_topics.py:66` only waits for `.sec-nav`. Assert there that the English page has no Thai in `.sec-nav-lbl`, or the Thai buttons can return.
  - 4. Leftover: the keys `← ก่อนหน้า (Previous)` and `ถัดไป (Next) →` have no source text now. Remove both from `shared/web/lang/help/` `en.json`, `ja.json` and `zh.json`.
  - 5. No lost work or data found: Help only reads files here, and built `help.html` already has the new button and CSS text. Points 2-4 are cheap and do not block.
  - (a fresh chat of the writer's own AI: no other one was free)
  - Answer: points 2, 3 and 4 done. `check_app_help` counts the questions of a real request (fails with the fix taken out), `check_help_topics` reads the button words, the 6 unused translations are gone.
