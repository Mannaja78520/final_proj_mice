# Find text in the wrong language on every page and fix it

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Queue-reason: waiting for provider capacity
Priority: urgent
Queue: auto
Tier: normal
Kind: project
Conversation: auto-202612231546
Lease-until: 2026-12-23 23:31 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 22:46 +0700
Branch: claude/lang-rescan-1223
Last commit: -
Plan: -

## Goal
User 2026-11-23 and 2026-12-23: no Thai text in English mode (and the same for the other languages) on any page of any app.

## Requirements and decisions
- 2026-12-23 (project thread, user): spread the waiting computer work over the available AIs and really do it.
- Work only in this worktree. Do not start work from other task files. Do not touch the running hub, Voice, the robot or its Wi-Fi: use your own hub copy on a free port with throwaway data, and stop only what you started.
- Friend repos (Face_Regonize, Photobooth, APOE, All-Jao-Games) are read-only.
- Fix text and translations only. Layout and CSS belong to `web-visual-1223`, which runs at the same time: write layout problems down here, do not fix them.
- The older task `lang-leftovers-1123` is merged up to PR 211; only its rescan is left. Its icon item is not part of this task.
- Accepted when: the scan ran over every page in its `pages.json` in th, en, zh and ja; every hit is fixed or listed here with the reason it is right (names, product names); a second scan shows no new hit; `--changed` QC is green and the PR is merged.

## Doing now
Plan: (1) serve this branch with `python tools/visual/serve_hub.py` on a free port. (2) `node tools/lang_scan/scan.js <hub> _out/lang.json` and again with `help` (set NODE_PATH to `npm root -g`). (3) Fix hits with `tools/lang_add.py` or in the page source, never in a generated legacy file. (4) Scan again and compare the counts.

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
1. Run the scan and write the number of hits per language here.
2. Fix, scan again, QC, PR with label auto-merge.

## Blocked
- nothing

