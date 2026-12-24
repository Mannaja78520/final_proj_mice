# Make every app easy for non-engineers

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Kind: project
Queue-reason: wake
Priority: urgent
Tier: normal
Queue: auto
Conversation: auto-202612241050
Lease-until: 2026-12-24 18:35 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 17:50 +0700
Branch: claude/ux-nonengineer-1120
Last commit:
Plan:

## Goal
Make every app easy for people who are not engineers. Errors and Help are done (PRs 135-140, 146, 147); still open: the visible labels on the Gacha, Faces and Studio panels.

## Requirements and decisions
- 2026-12-24 (user): finish all leftover work. No lab, robot or NUC work in this task.

## Doing now
1. Load the skills `design:ux-copy` if present, `webapp-design` and `plain-speak`.
2. List every visible label on the Gacha, Faces and Studio panels that a designer would not understand (file:line, old text, new text). At most 40, only clear cases.
3. Change the words in all four languages with `tools/lang_add.py`, rebuild with `python tools/build_web.py`. Do not change ids, functions or layout.
4. Files changed (why; how checked): apps/gacha/index.html and apps/gacha/lang/{ja,th,zh}.json (Prize machines tuning words), nong/main_python_set_nong/web/html_parts/{pose,robot,timeline}.html and web/index.html (Studio words), shared/web/lang/{ja,th,zh}.json; checked by web_look pictures and check_gacha_ui. Faces panel read in full 2026-12-24: no unclear label found, no change.
5. Checked by: `tools/web_look.py` pictures looked at by a second AI, and `python qc/run_qc.py --changed --quiet`.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| apps/gacha/index.html | Plain labels (20 tuning/action/sensor strings) | committed | run_qc --changed (2298 pass, 0 code fail); web_look | 7703e20b |
| apps/gacha/lang/ja.json | Japanese strings for reworded Gacha labels | committed | run_qc --changed | 7703e20b |
| apps/gacha/lang/th.json | Thai strings for reworded Gacha labels | committed | run_qc --changed | 7703e20b |
| apps/gacha/lang/zh.json | Chinese strings for reworded Gacha labels | committed | run_qc --changed | 7703e20b |
| nong/main_python_set_nong/web/html_parts/pose.html | Plain labels (plane dropdown) | committed | run_qc --changed; web_look | 7703e20b |
| nong/main_python_set_nong/web/html_parts/robot.html | Plain labels (USB direct, module number) | committed | run_qc --changed; web_look | 7703e20b |
| nong/main_python_set_nong/web/html_parts/timeline.html | Plain label (Check for collisions) | committed | run_qc --changed; web_look | 7703e20b |
| nong/main_python_set_nong/web/index.html | Rebuilt Studio HTML | committed | run_qc --changed; web_look | 7703e20b |
| shared/web/lang/ja.json | Japanese strings for reworded Studio labels | committed | run_qc --changed | 7703e20b |
| shared/web/lang/th.json | Thai strings for reworded Studio labels | committed | run_qc --changed | 7703e20b |
| shared/web/lang/zh.json | Chinese strings for reworded Studio labels | committed | run_qc --changed | 7703e20b |
| qc/checks/check_gacha_ui.py | Updated button text selectors | committed | run_qc --changed | 7703e20b |
| docs/CHANGELOG.md | Rebuilt changelog | committed | run_qc --changed | 6788e295 |
| docs/changelog/entries/2026-12-24-plain-gacha-studio-labels.md | Changelog entry with Web skills line | committed | run_qc --changed | 6788e295 |
| docs/changelog/looks/ux-nonengineer-1120.json | web_look review record (gemini reviewed claude) | committed | run_qc --changed | 7703e20b |

## Next
1. Open PR from `claude/ux-nonengineer-1120` with label `auto-merge`.
2. Track GitHub `quick-qc` and `full-qc` until merged.
3. Local QC note: `run_qc.py --changed --quiet` had 2298 passed, 4 failed due to shell `TEMP`/`TMP` pointing inside worktree (`.local/ai-scratch`). Re-ran `check_qc_probe_integrity` and `check_gestures` with `TEMP`/`TMP`/`TMPDIR` set to `C:\Users\manma\AppData\Local\Temp`: 71 passed, 0 failed (46.6s). `check_studio_music_ui` flaked in parallel, passed 2/2 alone.

## Blocked
- nothing
