# Audit main web pages with the web skills and fix page jump on load

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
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
Branch: claude/web-jump-1224
Last commit:
Plan:

## Goal
Nothing on a MICE page may jump while it loads. The TV, Help and Studio pages are fixed (PR 571); still open: the Hub first-visit banner, Gacha, and the Lab test and Photobooth pages at phone width.

## Requirements and decisions
- 2026-12-24 (user): finish all leftover work. No lab, robot or NUC work in this task.

## Doing now
1. Load the skills `fix-layout-shift`, `webapp-design` and `agent-browser` from `.agents/skills/`.
2. Measure the shift on `/`, Gacha, Lab test and Photobooth at 390 and 1440 px, slow network, no cache. Write the numbers here.
3. Fix the cause in the page source (`main_python/web/home/`, `apps/gacha/index.html`, `apps/lab-test/`, `apps/photobooth/`), then `python tools/build_web.py`. Reserve the space; never hide or delay content.
4. Checked by: the same measurement after the fix, `tools/web_look.py` pictures looked at by a second AI, and `python qc/run_qc.py --changed --quiet`.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Next
1. Start with step 1 of `## Doing now`.

## Blocked
- nothing
