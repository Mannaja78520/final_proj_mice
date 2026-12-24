# Make every app easy for non-engineers

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Queue-reason: wake
Priority: urgent
Tier: normal
Queue: auto
Conversation: auto-202612241008
Lease-until: 2026-12-24 17:53 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 17:08 +0700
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

## Next
1. Start with step 1 of `## Doing now`.

## Blocked
- nothing
