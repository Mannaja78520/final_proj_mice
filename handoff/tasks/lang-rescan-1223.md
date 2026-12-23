# Find text in the wrong language on every page and fix it

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Queue-reason: waiting for provider capacity
Priority: urgent
Queue: auto
Tier: normal
Kind: project
Conversation: auto-202612231546
Lease-until: 2026-12-24 00:39 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 23:54 +0700
Branch: claude/lang-rescan-1223
Last commit: 64ada4fe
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
Baseline: 3c4197c3

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/faces/index.html` | - | modified | not run | b3c3a994 |
| `apps/faces/lang/ja.json` | - | modified | not run | b3c3a994 |
| `apps/faces/lang/th.json` | - | modified | not run | b3c3a994 |
| `apps/faces/lang/zh.json` | - | modified | not run | b3c3a994 |
| `apps/voice/app.js` | - | modified | not run | b3c3a994 |
| `apps/voice/index.html` | - | modified | not run | b3c3a994 |
| `apps/voice/index.legacy.html` | - | modified | not run | b3c3a994 |
| `apps/voice/lang/en.json` | - | modified | not run | b3c3a994 |
| `apps/voice/lang/ja.json` | - | modified | not run | b3c3a994 |
| `apps/voice/lang/th.json` | - | modified | not run | b3c3a994 |
| `apps/voice/lang/zh.json` | - | modified | not run | b3c3a994 |
| `docs/CHANGELOG.md` | - | modified | not run | 64ada4fe |
| `docs/changelog/entries/2026-12-23-lang-rescan-1223.md` | - | added | not run | 64ada4fe |
| `main_python/web/home/parts/home.html` | - | modified | not run | b3c3a994 |
| `main_python/web/home/parts/home.js` | - | modified | not run | b3c3a994 |
| `main_python/web/home/parts/modules.js` | - | modified | not run | b3c3a994 |
| `main_python/web/home/parts/shared_pcs.js` | - | modified | not run | b3c3a994 |
| `main_python/web/home/parts/usb.js` | - | modified | not run | b3c3a994 |
| `main_python/web/hub.html` | - | modified | not run | b3c3a994 |
| `shared/web/MICE-lang.js` | - | modified | not run | b3c3a994 |
| `shared/web/lang/help/ja.json` | - | modified | not run | b3c3a994 |
| `shared/web/lang/help/th.json` | - | modified | not run | b3c3a994 |
| `shared/web/lang/help/zh.json` | - | modified | not run | b3c3a994 |
| `shared/web/lang/ja.json` | - | modified | not run | b3c3a994 |
| `shared/web/lang/th.json` | - | modified | not run | b3c3a994 |
| `shared/web/lang/zh.json` | - | modified | not run | b3c3a994 |

## Facts found
- Scan hits, first -> after fixes: th home 7>4, help 101>96, studio 9>3, camera 4>4, voice 103>33, gacha 2>2, faces 24>3, photobooth 1>1, all-jao 3>3. en: camera thai 3>3, voice thai 58>18, voice cjk 11>5, faces thai 1>1. zh: home 26>13, help 176>171, voice 103+58>35+18, faces 24+1>3+1, gacha 7>7. ja: home 23>13, help 178>173, voice 103+58>35+18.
- Kept hits, and why: translated zh/ja sentences that hold a product name or technical word (scanner flags 2+ Latin words); product and brand names (Nong Studio, All-Jao Games, camera and voice names, Google Gemini, Typhoon, Microsoft Edge/Azure, Google Sheet, CP210x); scenario, device and person names (data); wake words and word chips the robot hears or says; the Thai particles quoted in the voice description; commands, URLs, paths and error strings; technical diagnostic lines behind the technical switch.
- zh.json and ja.json already mapped two camera-card keys to the wrong language (English / Chinese). Fixed.
- The QC fake DOM has no `append` / `replaceChildren`: apps/voice/app.js uses `addText()` (appendChild + createTextNode).
- Scan on this PC needs PW_CHANNEL=chrome and a Node `playwright` module (a local shim in .local/shim was used).
- While this task holds its lease, `check_ai_dispatch` (and the land cycle in `check_dev_tools`) can fail locally: "claude holds the lease".
- Layout problems seen: none noted. Home page shifts while the module list loads; the same on origin/main (belongs to web-visual-1223).
- `check_dev_tools` land cycle fails 6 checks on this PC on a clean origin/main too: not from this branch.

## Done
- Scanned all pages in pages.json in th, en, zh, ja; fixed the missing texts; scanned again.

## Next
1. Open the PR (see Blocked), label auto-merge, follow to merge. Local --changed QC: 4730 passed, 12 failed (6 lease, 6 also on origin/main).

## Blocked
- PR not opened: the session had no permission for the GitHub connector and this PC has no `gh`. Branch is pushed. Open https://github.com/Mannaja78520/final_proj_mice/compare/main...claude/lang-rescan-1223?expand=1 and add the label auto-merge.
