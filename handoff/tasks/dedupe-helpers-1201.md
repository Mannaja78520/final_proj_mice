# Find and merge duplicate functions within each app

Owner: claude:vdelor
Updated: 2026-12-01 03:05 +0000
Branch: claude/project-thread-vdelor
Last commit: this checkpoint
Plan: A60-1

## Goal
User 2026-12-01: check for duplicated helpers inside ONE app (cross-app is fine),
measure how much code/tokens they cost, merge into one where safe, judge OOP;
also say per merge if it risks breaking anything and whether speed/memory change.

## Doing now
Open the PR, full QC on the PC, then auto-merge label.

## File status
Baseline: 6da5d6a

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/dedupe-helpers-1201.md` | task file | done | n/a | this checkpoint |
| `tools/build_complete_thesis_bundle.py` | deleted (copy of build_thesis_bundle.py) | done | quick QC cloud | this checkpoint |
| `apps/voice/app.js` (+ built index.html, index.legacy.html) | VoiceApp.addOption + numIn replace 18 hand-built copies | done | voice checks cloud green | this checkpoint |
| `apps/faces/service.py` | ws_source/poll_source share event_source(kind) | done | faces checks cloud green | this checkpoint |
| `main_python/gacha.py` | _int imported from gacha_stock._n | done | gacha checks cloud green | this checkpoint |
| `main_python/hub_probe.py`, `main_python/hub_busmap.py` | one _ask_on(ser, line, s) for 3 copies | done | probe/busmap checks cloud green | this checkpoint |
| `qc/lib/qc.py`, `qc/lib/browser.py`, `qc/lib/fake_serial.py` | free_port, load_module, c_code, fn_source, first_error, mark_value, mark_kv, uploads | done | 35 touched checks cloud green (env-only fails) | this checkpoint |
| `qc/checks/*.py` (35 files) | use the shared helpers | done | same run | this checkpoint |
| `qc/checks/check_one_helper_copy.py`, `qc/data/helper_copies_allowed.json` | guard: same-app copied body fails | done | sabotage 2/2 caught | this checkpoint |
| `docs/systems.json`, `docs/systems/*`, `docs/PLAN.html`, `docs/changelog/entries/2026-12-01-one-helper-copy.md`, `docs/CHANGELOG.md` | map, plan A60, changelog | done | quick QC | this checkpoint |

## Facts found
- Audit scripts (jscpd 4 + AST/acorn function hashes) ran in the cloud scratchpad; numbers in the PR body.
- Live code (no patches/, vendor/, built app.js) = 179k lines; copy-paste within an app < 1.2% everywhere except tools (6.7%, the thesis bundle copy) and main_python/web_gemini+web_ox (48%, user chose to keep /g/ /o/ in A45-13).
- patches/ folders = 30 MB, ~637k lines of old full-file snapshots (3.5x the live code). .gitignore:79-81 already hides firmware/ and nong/ patches from rg; main_python/patches (4.7 MB html) and scient_test/patches are not hidden.
- Cloud QC env-only failures (also on main 6da5d6a): no PlatformIO, launchers "Reset Hub Password.bat / Start|Stop PC Assistant.bat" stray in check_alone_apps (fails on main too), Firmware row timeout, mujoco, Windows path case.
- tools/build_complete_thesis_bundle.py == tools/build_thesis_bundle.py except one line where the copy has a bug (\n\n becomes a real newline inside a JS string).
- apps/voice/app.js builds <option> by hand in ~16 places.

## Done
- Merges + guard check committed on the branch; touched checks + quick suite run in the cloud.

## Next
1. Full QC on the PC (python qc/run_qc.py --quiet), then mark PR ready + label auto-merge.

## Blocked
- nothing
