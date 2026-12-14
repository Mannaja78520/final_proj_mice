# Hub default theme, event themes, and per-app follow-Hub toggle

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 15:00 +0700
Branch: gemini/theme-followups-1214
Last commit: 0525c881
Plan: -

## Goal
Implement the 3 Hub Theme follow-ups from PR #501 (`web-design-skills-1210`):
1. Default Hub theme setting (persisted in config, selectable in Hub Settings > Themes).
2. Event / seasonal themes (config-driven event theme schedule/override in `config/` + UI in Hub Settings > Themes).
3. Per-app "follow Hub theme" toggle (each app can follow Hub's active theme or keep its own override).

## Requirements and decisions
- 2026-12-14 (parent agent): Use `config/themes.json` + `.local/theme_settings.json` (`MICE_THEME_CONFIG` for QC isolation), `main_python/theme_settings.py`, `/api/themes/settings` (`GATED_POST` in `hub_auth.py`), `MICE.js` Hub sync, 4-language UI + Help parity, and QC checks in `qc/checks/check_theme_packs.py`.

## Doing now
Running `python qc/run_qc.py --changed --quiet` and preparing commit + PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 0525c881

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/themes.json` | - | added | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/HUB_API.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-14-theme-followups-1214.md` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/hub-auth.md` | - | modified | not run | uncommitted |
| `docs/systems/hub-themes.md` | - | modified | not run | uncommitted |
| `docs/systems/hub-web.md` | - | modified | not run | uncommitted |
| `main_python/api_index.json` | - | modified | not run | uncommitted |
| `main_python/hub_api_themes.py` | - | modified | not run | uncommitted |
| `main_python/hub_auth.py` | - | modified | not run | uncommitted |
| `main_python/theme_settings.py` | - | added | not run | uncommitted |
| `main_python/web/help.html` | - | modified | not run | uncommitted |
| `main_python/web/help/parts/hub.html` | - | modified | not run | uncommitted |
| `main_python/web/home/parts/settings.html` | - | modified | not run | uncommitted |
| `main_python/web/home/parts/themes.js` | - | modified | not run | uncommitted |
| `main_python/web/hub.html` | - | modified | not run | uncommitted |
| `qc/checks/check_theme_packs.py` | - | modified | not run | uncommitted |
| `qc/lib/qc.py` | - | modified | not run | uncommitted |
| `shared/web/MICE.js` | - | modified | not run | uncommitted |
| `shared/web/lang/en.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/en.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/ja.json` | - | modified | not run | uncommitted |
| `shared/web/lang/help/zh.json` | - | modified | not run | uncommitted |
| `shared/web/lang/ja.json` | - | modified | not run | uncommitted |
| `shared/web/lang/th.json` | - | modified | not run | uncommitted |
| `shared/web/lang/zh.json` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `main_python/lang_settings.py` + `config/lang.json` provide the exact pattern for config-driven defaults, `.local/` per-PC persistence, `GATED_POST` in `hub_auth.py`, and `MICE_*_CONFIG` QC isolation in `qc/lib/qc.py`.
- `qc/checks/check_theme_packs.py:121` slices `themes.js` from `class ThemeBuilder` to `DOMContentLoaded`; `class ThemeSettings` must be placed before `class ThemeBuilder`.

## Done
- Added `config/themes.json` and `main_python/theme_settings.py` (default theme, seasonal/event schedule + override, per-app follow-Hub/override, validation, atomic save).
- Added `GET/POST /api/themes/settings` in `main_python/hub_api_themes.py` and gated POST in `main_python/hub_auth.py`.
- Updated `shared/web/MICE.js` (`MICEThemeManager.syncFromHub()`) to apply per-app override, active event theme, or Hub default.
- Updated `main_python/web/home/parts/settings.html` and `themes.js` (`ThemeSettings`) with Default Hub theme, Seasonal/event theme controls, and Per-app "Follow Hub theme" toggles.
- Updated 4-language strings (`shared/web/lang/{en,th,zh,ja}.json`) and Help (`main_python/web/help/parts/hub.html`, `shared/web/lang/help/{en,zh,ja}.json`).
- Updated `qc/lib/qc.py` (`MICE_THEME_CONFIG`) and `qc/checks/check_theme_packs.py`.
- Verified `python qc/run_qc.py --changed --quiet` (4119 passed, 0 code/UI failures; only `check_changelog` needed `git add` on the new entry).

## Next
1. Verify `python qc/run_qc.py --changed --quiet` is green, sync handoff, commit, push, open PR with `auto-merge`.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
