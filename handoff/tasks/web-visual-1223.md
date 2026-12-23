# Old and new web pages side by side, fix real regressions

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue: auto
Tier: normal
Kind: project
Conversation: send-202612232224
Lease-until: 2026-12-23 23:09 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 22:24 +0700
Branch: claude/web-visual-1223
Last commit: -
Plan: -

## Goal
User 2026-12-23: do the leftover web visual test (item 1 of `visual-regression-1123`): compare old and new web pages, find what the redesign broke, fix real regressions.

## Requirements and decisions
- 2026-12-23 (project thread, user): spread the waiting computer work over the available AIs and really do it.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi: use your own hub copy on a free port with throwaway data, and stop only what you started.
- Friend repos (Face_Regonize, Photobooth, APOE, All-Jao-Games) are read-only.
- Fix layout and CSS only. Text and translations belong to `lang-rescan-1223`, which runs at the same time: write wrong text down here, do not fix it.
- Load the web skills named in `docs/ai_rules/packs/ui_design.md` before changing a page.
- Accepted when: ja desktop and phone (dark and light) plus the indigo and carnival themes were shot for old and new; every difference over 2% was looked at and is listed here as "wanted" or "bug"; every bug is fixed with a check that fails without the fix; `--changed` QC is green and the PR is merged.

## Doing now
Plan: (1) old = a git worktree of 8865359 under `.staging/`, new = this branch, each served by `python tools/visual/serve_hub.py` on its own free port. (2) `node tools/visual/shoot.js <base> <out> --lang=ja`, then the themes. (3) `python tools/visual/compare.py old new cmp --min 0.02` and look at the biggest differences first. (4) Fix real regressions, one check each. Screenshots stay in `_out/`, not in git.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 274dc12e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Facts found
- none yet

## Done
- nothing yet

## Next
1. Start the two hubs and take the ja screenshots.
2. Compare, list the findings here, fix, QC, PR with label auto-merge. At most 3 rounds per finding.

## Blocked
- nothing

