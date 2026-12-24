# Make every app easy for non-engineers

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude_agy
Kind: project
Queue-reason: explicit queue
Priority: urgent
Tier: normal
Queue: auto
Conversation: auto-202612240843
Lease-until: 2026-12-24 16:28 +0700
Status: doing
Waiting-for:
Updated: 2026-12-24 15:43 +0700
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
4. Checked by: `tools/web_look.py` pictures looked at by a second AI, and `python qc/run_qc.py --changed --quiet`.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Next
1. Start with step 1 of `## Doing now`.

## Blocked
- nothing
