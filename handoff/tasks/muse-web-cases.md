# Local model writes the missing web page tests

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: gemini:ai-watch
Queue: auto
ETA: 2027-01-02 15:30
Left: four test jobs, reading them, QC and the pull request
ETA-why: one job took 5 to 10 minutes, and the card is shared
Tier: hard
Kind: project
Conversation: auto-20270102145327
Lease-until: 2027-01-02 15:38 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 14:53 +0700
Branch: claude/muse-web-cases
Last commit: -
Plan: -

## Goal
User 2027-01-02: "ทุกงานเลยให้มันเขียนตรวจเองด้วยก็ได้แล้วก็ทำๆๆๆ", and a cloud AI reads the diff before it lands. The local model writes the web page tests that are still missing.

## Facts found
- Muse's reading job `cases-covered` said NONE for 24 of 24 cases. Wrong: 30 is in check_no_webgl, 32 in check_studio_bad_number, 34 in check_studio_library_audio:69, 24 in check_dialog_escape. Do not use it to search a whole folder.
- Jobs: `D:/local-ai/web_cases.py` (4 jobs, one after another, log `D:/local-ai/web_cases.log`), worktree `.staging/muse-web-cases`. Judge `D:/local-ai/judge_break.py`: green on the product and red after the product is broken on purpose.

## Next
1. Read the diff of each job, drop weak ones, full changed QC, one draft PR, a cloud AI reads it.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Objections
Checked `nong/main_python_set_nong/web/app_parts/project_save_load.js`, `qc/checks/check_studio_double_save.py`, `qc/checks/check_help_search_lang.py`, `qc/checks/check_voice_start_page.py`, `qc/checks/check_gacha_first_kind.py`, and `docs/changelog/entries/2027-01-02-web-save-twice.md`:
- `check_help_search_lang.py` originally used `if search:` / `if empty:`, which silently skipped assertions if a mark was missing. Fixed to `if t.ok(search, ...)` / `if t.ok(empty, ...)`.
- `project_save_load.js` had an extra unreachable `return saveAllInFlight;` line after the IIFE return. Removed.
- `docs/changelog/entries/2027-01-02-web-save-twice.md` was untracked and missing `Fixed before: no`. Added `Fixed before: no` and rebuilt `docs/CHANGELOG.md`.
- `docs/systems/studio.md`, `app-voice.md`, `app-gacha.md`, `qc.md` were out of date after the four new checks; rebuilt with `python tools/systems.py build`.
- `check_web_look` requires a real picture of `/studio/` (and an AI look) because `project_save_load.js` is in `nong/main_python_set_nong/web/app_parts/`.

## Doing now
Finishing metadata/QC gates (`check_changelog`, `check_web_skills`, `check_web_look`, `check_systems`), running `python qc/run_qc.py --changed --quiet`, committing owned changes, pushing `claude/muse-web-cases`, opening a draft PR for review, and running `python tools/rule_check.py`.

## File status
Baseline: a9a905fdf (origin/main merge-base)

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `nong/main_python_set_nong/web/app_parts/project_save_load.js` | Guard `saveAll()` with `saveAllInFlight` and remove dead return | done | `run_qc --changed` (348 passed), `web_look` | `edb90f833` |
| `nong/main_python_set_nong/web/app.js` | Rebuilt from `app_parts/` | done | `build_web.py` / `web_look` | `edb90f833` |
| `nong/main_python_set_nong/web/app.legacy.js` | Rebuilt from `app_parts/` | done | `build_web.py` | `edb90f833` |
| `qc/checks/check_studio_double_save.py` | New test: double Save writes once and keeps `.bak` | done | `run_qc --changed` (348 passed) | `d319b09fe` |
| `qc/checks/check_help_search_lang.py` | New test: Help search in th/ja/zh; fail on missing marks | done | `run_qc --changed` (348 passed) | `edb90f833` |
| `qc/checks/check_voice_start_page.py` | New test: Voice helper start/retry with API stand-in | done | `run_qc --changed` (348 passed) | `7f91cd30c` |
| `qc/checks/check_gacha_first_kind.py` | New test: first prize kind saved and kept after reload (wait for iframe `load`) | done | `check_gacha_first_kind` PASS (5/5, 12.2s) | this checkpoint |
| `docs/experiments/rule_check_trial.md` | Recorded `rule_check.py` trial row (8 of 10) | done | `rule_check.py record` | this checkpoint |
| `docs/changelog/entries/2027-01-02-web-save-twice.md` | Change-log entry with `Fixed before: no` and `Web skills: none - ...` | done | `check_changelog` / `check_web_skills` | `edb90f833` |
| `docs/changelog/looks/muse-web-cases.json` | `/studio/` 390px/1280px pictures reviewed by `codex`; 7 pre-existing findings answered | done | `web_look.py status` complete | `edb90f833` |
| `docs/CHANGELOG.md` | Rebuilt changelog | done | `changelog.py build` | `edb90f833` |
| `docs/systems/app-gacha.md` | Rebuilt systems map (+`check_gacha_first_kind`) | done | `systems.py build` | `edb90f833` |
| `docs/systems/app-voice.md` | Rebuilt systems map (+`check_voice_start_page`) | done | `systems.py build` | `edb90f833` |
| `docs/systems/hub-apps.md` | Rebuilt systems map (+`check_voice_start_page`) | done | `systems.py build` | `edb90f833` |
| `docs/systems/hub-studio.md` | Rebuilt systems map (+`check_studio_double_save`) | done | `systems.py build` | `edb90f833` |
| `docs/systems/qc.md` | Rebuilt systems map (+4 new checks) | done | `systems.py build` | `edb90f833` |
| `docs/systems/studio.md` | Rebuilt systems map (+`check_studio_double_save`) | done | `systems.py build` | `edb90f833` |
| `handoff/tasks/muse-web-cases.md` | Task record, objections, file status | done | - | this checkpoint |

## Done
- Reviewed all 4 local-model test commits (`d319b09fe`, `6ec4270db`, `7f91cd30c`, `ff8868853`) and cleaned up `project_save_load.js` and `check_help_search_lang.py`.
- Added `Fixed before: no` to `docs/changelog/entries/2027-01-02-web-save-twice.md`, rebuilt `docs/CHANGELOG.md` and `docs/systems/*.md`.
- Captured `/studio/` pictures at 390px and 1280px with `tools/web_look.py shoot`, obtained `codex` review, answered 7 pre-existing findings, saved `docs/changelog/looks/muse-web-cases.json`.
- `rule_check.py` trial reviewer (`flash`) caught a pre-reload DOM race in `check_gacha_first_kind.py:44-45`; fixed to await iframe `load` event.

## Next
1. Verify `check_changelog`, `check_web_skills`, `check_web_look`, `check_systems`, and `check_gacha_first_kind` pass.
2. Commit `check_gacha_first_kind.py` and `handoff/tasks/muse-web-cases.md`, push `claude/muse-web-cases`, open draft PR for independent review.

## Blocked
- nothing

## Tried
- Tried 2027-01-02 15:02:17 gemini (normal): a code change - failed: still red: check_web_skills, check_web_look
