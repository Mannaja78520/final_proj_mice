# A holiday theme on the calendar must not change what QC measures

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 01:22 +0700
Branch: claude/qc-holiday-theme-1225
Last commit: e2d2be0b
Plan: -

## Goal
man (24 Dec 22:54): continue until everything is finished. Found on the way: from 25 December the Hub's New Year theme replaces the theme a check saved, so `check_theme_first_paint` fails 8 of 17 on every branch. GitHub runs in UTC, so from 07:00 Thai time it would block every PR until 5 January.

## Requirements and decisions
- Fix the test set-up, not the product: the holiday theme works as designed (`config/themes.json`, 25 Dec to 5 Jan).
- Fixed in the shared hub start, not in one check: `check_theme_contrast` also saves a theme, still passes, but would measure the holiday theme without saying so.

## Doing now
Plan:
1. `qc/lib/qc.py` `start_hub()`: write the throwaway theme settings file with the seasonal schedule off.
2. `qc/checks/check_theme_first_paint.py`: on 25 December the shipped schedule has a theme and the QC hub shows none (dates are passed in, so it proves this on any day).
3. Run every check that uses themes, sabotage step 1, `--changed` QC.
Risk: a check that expects the schedule on by default. `check_theme_packs` covers the schedule in and out of season with fixed dates, and is run.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: e04d581d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | e2d2be0b |
| `docs/changelog/entries/2026-12-25-qc-holiday-theme.md` | - | added | not run | e2d2be0b |
| `docs/systems/hub-themes.md` | - | modified | not run | e2d2be0b |
| `qc/checks/check_theme_first_paint.py` | - | modified | not run | e2d2be0b |
| `qc/lib/qc.py` | seasonal schedule off in the test Hub | modified | not run | e2d2be0b |

## Facts found
- `shared/web/MICE.js` `syncFromHub()` applies the event theme after a fetch, so during a holiday a page first draws the saved theme and then changes. Seen by people too; a separate product question, not changed here.

## Done
- nothing landed yet

## Next
1. Second AI reads the plan and diff, QC, PR.

## Blocked
- nothing

## Plan review
- Round 1, gemini: APPROVE
  - Verified assumptions in `themes.json`, `theme_settings.py`, `MICE.js`, and `qc.py`: writing `{"event": {"enabled": false}}` to the throwaway `MICE_THEME_CONFIG` in `start_hub()` disables the 12-25..01-05 `aurora` override with zero product-code changes and no risk to real `.local/theme_settings.json`.
  - Verified callers: `serve_hub.py` (used by `web_look.py` and `help_shots.py`), `check_theme_contrast.py`, `check_themes.py`, and `check_studio_theme.py` all keep working or get fixed too; `check_theme_packs.py` tests the schedule directly with fixed dates.
  - Non-blocking note: in `check_theme_first_paint.py`, passing `json.loads(F.get(base + "/api/themes/settings")[1])["settings"]` to `active_event(..., today=day)` would also prove the live Hub route reads `MICE_THEME_CONFIG` on off-season dates.
Plan decision: claude - go ahead as planned; the note about the live route is not needed, the page checks on 25 December already read it and fail without the fix.
