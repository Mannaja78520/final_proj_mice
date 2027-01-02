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
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">

## Tried
- Tried 2027-01-02 15:02:17 gemini (normal): a code change - failed: still red: check_web_skills, check_web_look
