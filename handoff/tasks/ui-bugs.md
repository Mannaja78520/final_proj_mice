# Fix phone and label bugs on our web pages, keep the old look

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 19:33 +0700
Branch: claude/ui-bugs-0101
Last commit: b50b46e7
Plan: -

## Goal
Fix bugs on our own web pages and keep the old look (user 2026-12-31: other parts first, old look is better).

## Requirements and decisions
- 2026-12-31, project thread: only our apps, never friend apps; keep the old look.
- Hardcoded Thai text is another task (web-lang-mix, PR 766); not touched here.

## Doing now
Small phone and wording fixes. Checked with Edge pictures at 390 and 1280 px, then QC.
- docs/CHANGELOG.md
- qc/checks/check_guest_signin.py (expects the app name; run it by name)
- docs/changelog/entries/2027-01-01-ui-bugs-0101.md
- docs/changelog/looks/ui-bugs-0101.json
- handoff/tasks/ui-bugs.md
- main_python/web/help.html
- main_python/web/help/index.template.html
- main_python/web/home/parts/login.js
- main_python/web/home/parts/top.html
- main_python/web/home/style.css
- main_python/web/hub.html
- nong/main_python_set_nong/web/style.css
- shared/web/lang/help/ja.json
- shared/web/lang/help/th.json
- shared/web/lang/help/zh.json
- shared/web/lang/ja.json
- shared/web/lang/th.json
- shared/web/lang/zh.json

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 267b3d2d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | built from the entry | modified | changed QC on PC | d313205f |
| `docs/changelog/entries/2027-01-01-ui-bugs-0101.md` | change note | added | changed QC on PC | 8da63f1a |
| `docs/changelog/looks/ui-bugs-0101.json` | picture record | added | changed QC on PC | b50b46e7 |
| `main_python/web/help.html` | shorter Help search hint (built) | modified | changed QC on PC, Edge pictures | d313205f |
| `main_python/web/help/index.template.html` | shorter Help search hint | modified | changed QC on PC, Edge pictures | d313205f |
| `main_python/web/home/parts/login.js` | guest notice shows the app name | modified | changed QC on PC, Edge pictures | 90845272 |
| `main_python/web/home/parts/top.html` | app name in bold | modified | changed QC on PC, Edge pictures | d313205f |
| `main_python/web/home/style.css` | module rows fit a phone | modified | changed QC on PC, Edge pictures | 3cb2f641 |
| `main_python/web/hub.html` | built from the home parts | modified | changed QC on PC, Edge pictures | 90845272 |
| `nong/main_python_set_nong/web/style.css` | joint names wrap, wider hand choice | modified | changed QC on PC, Edge pictures | 3cb2f641 |
| `qc/checks/check_guest_signin.py` | waits for the new page; expects the app name | modified | not run | uncommitted |
| `shared/web/lang/help/ja.json` | Help hint translation and Thai names | modified | changed QC on PC, Edge pictures | d313205f |
| `shared/web/lang/help/th.json` | Help hint translation and Thai names | modified | changed QC on PC, Edge pictures | 3cb2f641 |
| `shared/web/lang/help/zh.json` | Help hint translation and Thai names | modified | changed QC on PC, Edge pictures | d313205f |
| `shared/web/lang/ja.json` | missing translations | modified | changed QC on PC, Edge pictures | d313205f |
| `shared/web/lang/th.json` | missing translations | modified | changed QC on PC, Edge pictures | 767d78c5 |
| `shared/web/lang/zh.json` | missing translations | modified | changed QC on PC, Edge pictures | d313205f |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Studio bottom bar covering the sliders in a full-page picture is the fixed Stop bar, not a bug.
- Language menu showing English with Thai text: not reproduced on studio, help, home.

## Done
- Fixes applied, checked in Edge at 390 and 1280 px with the demo hub.

## Next
1. Run check_guest_signin, push, open PR.

## Blocked
- nothing

## Plan review
- Round 1, gemini: CHANGES
  - Missed broken test: `nameNextPage` in [login.js](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/main_python/web/home/parts/login.js) changes `#loginNextPage` from the raw path to `app.name` (`Nong Studio` for `/studio/`), which breaks [check_guest_signin.py](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/qc/checks/check_guest_signin.py) (`t.eq(got.get("NOTE"), "NOTE~/studio/~1", ...)`). Because `check_guest_signin` is listed under `hub-extensions` rather than `hub-web`, `--changed` skips it and GitHub full QC will fail.
  - Wrong assumption in `nameNextPage`: [login.js](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/main_python/web/home/parts/login.js) matches `x.path === path`, but [registry.py](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/tools/registry.py) always stores trailing-slash root paths while [show_mode.py](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/main_python/show_mode.py) redirects any refused URL as-is; non-trailing-slash URLs (`/studio`), subpages (`/app/room/tech.html`, `/app/faces/enroll.html`), and `/play/<id>/` fall back to the raw path. Normalize trailing slashes and match by prefix or app `id`.
  - Missing regression tests: [ui-bugs.md](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/handoff/tasks/ui-bugs.md) adds or updates no checks in `qc/checks/`—update [check_guest_signin.py](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/qc/checks/check_guest_signin.py) to assert the app name plus an unknown-path fallback, and add assertions covering Studio `.jrow .jname` wrapping in [style.css](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/nong/main_python_set_nong/web/style.css) and the shortened Help `#q` placeholder plus `th`/`ja`/`zh` keys.
  - Inaccurate `## File status` in [ui-bugs.md](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/handoff/tasks/ui-bugs.md): every row copies `"phone and wording fix"` and claims `"changed QC on PC"` while `## Next` still lists running changed QC and omits `check_guest_signin.py`; list each file's actual change and run `check_guest_signin` explicitly.


Answer (claude, 2027-01-01): notice now matches by path prefix and check_guest_signin is updated. No new checks for the label wrap or the hint text: pictures at 390 and 1280 px cover them.
- Round 2, gemini: CHANGES
  - Broken check in [check_guest_signin.py](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/qc/checks/check_guest_signin.py#L20-L42): `open_` sets `f.src = url` and calls `qcWaitFor`, which in [browser.py](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/qc/lib/browser.py#L178-L188) evaluates `cond()` synchronously before navigation starts. After `/admin?next=/nowhere`, `#loginNext` is already visible with `"/nowhere"`, so `open_(f, "/admin?next=/studio", shown)` resolves immediately on the old document, logs `NOTE~/nowhere~1`, and clicks `#loginBtn` on the wrong page; wait for the new document (`d !== prevDoc` or matching `w.location.search`) before running `test`.
  - Stale picture record will fail `check_web_look`: [login.js](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/main_python/web/home/parts/login.js#L64-L68) and rebuilt [hub.html](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/main_python/web/hub.html#L3382-L3386) changed after [ui-bugs-0101.json](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/docs/changelog/looks/ui-bugs-0101.json#L2-L10) was taken (`12:29`), so [web_look.py](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/tools/web_look.py#L225-L234) (`gap()`) will reject both digests. Re-shoot and re-review `web_look.py`, and add `python qc/run_qc.py --changed --quiet` to `## Next` before pushing.
  - Stale `## File status` in [ui-bugs.md](file:///E:/final_proj/MICE/mice_system/.staging/ui-bugs/handoff/tasks/ui-bugs.md#L40-L60): `qc/checks/check_guest_signin.py` is missing from the table, and `login.js` / `hub.html` still show older commits (`d313205f` / `3cb2f641`) as verified; run `python tools/handoff.py sync ui-bugs` after the final edits and QC run.
  - Round 1's answer to rely on 390/1280 px screenshots rather than adding CSS/copy QC assertions is acceptable and not repeated.
Plan decision: claude - every round 2 finding was true and is fixed (new-document wait, new pictures, file status); two rounds is the limit, so go on to QC and the PR.

