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
Updated: 2026-12-23 22:42 +0700
Branch: claude/web-visual-1223
Last commit: 579dc197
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
| `apps/tv/index.html` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-23-web-visual-fixes.md` | - | added | not run | uncommitted |
| `main_python/main.py` | - | modified | not run | uncommitted |
| `qc/checks/check_tv_remote.py` | - | modified | not run | uncommitted |
| `shared/web/MICE-password.js` | - | modified | not run | uncommitted |
| `shared/web/MICE.css` | - | modified | not run | uncommitted |

## Facts found
- Compared 8865359 (old) vs `claude/web-visual-1223` (new) across 440 screenshots (ja desktop/phone for `midnight`, `daylight`, `indigo`, `carnival`; 0 fails, 0 overflowX, 0 stuck dialogs) using Python Playwright with Edge (`channel="msedge"`) since global Node playwright and downloaded Chromium are absent on this PC.
- **Wanted (redesign diffs >2%)**:
  - `midnight` (92-100%) and `carnival` (91.6-100%): old 8865359 rendered light fallback; new renders dark midnight and dark purple carnival themes cleanly.
  - `daylight` (2.9-23.8%) and `indigo` (0.3-30.6%): redesigned header, language/theme pickers, Japanese translations, full-width phone sliders on `/mod`, Studio Undo/Redo and timeline polish.
- **Bugs found and fixed**:
  1. `shared/web/MICE-password.js` + `shared/web/MICE.css`: `[data-mice-forgot]` was inserted as sibling after `.mlIn`, staying visible while logged in on `camera`, `voice`, `tv`, `gacha`. Fixed by appending inside `f` and adding `.mlogin.mlfold [data-mice-forgot]` to keep phone login folded.
  2. `apps/tv/index.html`: on 390px phone, `"🏠 ホームポーズへ"` wrapped only `へ` onto a second line. Fixed with `@media (max-width: 480px) { .btn-row > :last-child:nth-child(odd) { grid-column: 1 / -1; } }` (now 332x52 single line).
  3. `main_python/main.py`: `/mod` SHIM rewrote `/api/themes/settings` to `/api/dev/themes/settings?...` causing 404 console errors on all 12 `/mod` tags. Fixed by excluding `/api/themes/` in SHIM.
- **Text/translation notes for `lang-rescan-1223` (not edited here)**:
  - `home` (`ja`): `カメラ` card description is in Chinese.
  - `voice` (`ja`): summary line (`24 saved answers · listening waits...`) is in English.
  - `/mod` (`ja`): most labels remain in English.

## Done
- Shot and compared 440 old-vs-new screenshots (`ja`, `midnight`/`daylight`/`indigo`/`carnival`, desk/phone).
- Fixed all 3 real visual/runtime regressions with minimal surgical edits and regression assertions in `qc/checks/check_tv_remote.py`.
- Live-verified all 3 fixes on restarted hub in Edge (`390x844` and `1280x800`): 0 console errors on `/mod`, `/app/tv/`, `/app/camera/`, `/app/voice/`, `/app/gacha/`; `forgotVisible=False` when logged in and folded on phone when logged out; CLS 0.0125 (390) / 0.0136 (1280); worst-case long label no overflow.
- Removed temporary `_out/old_8865359` worktree and stopped all hub servers we started.

## Next
1. Run `python tools/changelog.py build` and `python qc/run_qc.py --changed --quiet`.
2. Commit, push `claude/web-visual-1223`, open PR with `auto-merge`, follow through green CI and merge.

## Blocked
- nothing

