# Hub UI: 4-language parity, Help, and reduced-motion design pass

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex:ai-watch
Tier: normal
Queue: auto
Conversation: codex dispatch
Lease-until: 2026-12-13 22:42 +0700
Status: doing
Waiting-for:
Updated: 2026-12-13 21:57 +0700
Branch: claude/ui-pass-hub-1213
Last commit: 4ace240d
Plan: -

## Goal
4-language UI (`th`/`en`/`zh`/`ja` static + dynamic + Help 4 languages) and `impeccable`/`animation-performance` design pass on Hub (`main_python/web/`).

## Requirements and decisions
- 2026-12-12 gemini (PR #472): queued this task: 4 languages static+dynamic, Help 4 languages, design/motion pass with themes.css tokens.
- 2026-12-13 user (Claude project chat, main timeline): take ui-pass for Hub, TV, Camera, Gacha as separate task/branch/PR per repo rules; check board, GitHub, leases and finished work first; do not overwrite others' work; steps needing a real Windows PC, camera or robot are reported as untested.
- 2026-12-13 claude: open PR #326 (Hub UI tidy, since 2026-12-02, conflicting with main) changes main_python/web/home/parts/apps_manage.html, tools.js, style.css, hub.html and webapp/index.html. To not overwrite it, this pass changes only shared/web/lang (where the Hub's texts live, main_python/lang_packs.py merged()); no Hub part, CSS or built file.
- 2026-12-13 claude: lang-default-rollout-1213 (PR #490) changes no code and leaves the Hub text gaps to this task, so shared/web/lang is edited here.
- Open: whether a browser may be installed in the cloud session for the 4-language scan and screenshots (asked the user 2026-12-13 20:55 +0700).

## Doing now
Run `python qc/run_qc.py --changed --quiet`, push, open draft PR.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4ace240d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | rebuilt | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-13-hub-ui-pass.md` | change log entry | added | not run | uncommitted |
| `shared/web/lang/en.json` | +3 Guest theme names | modified | not run | uncommitted |
| `shared/web/lang/ja.json` | +21 Hub texts | modified | not run | uncommitted |
| `shared/web/lang/th.json` | +18 Hub texts | modified | not run | uncommitted |
| `shared/web/lang/zh.json` | +21 Hub texts | modified | not run | uncommitted |

## Facts found
- Static scan of main_python/web/home parts: 168 texts, missing were 5 status words, the Pair button and the 3 Guest theme options (Thai/English labels).
- JS scan: 13 whole sentences set as textContent or title had no th/zh/ja; texts joined from several pieces (for example "Not logged in on PC — …", "N PC(s) on this network did not answer") need a page change and are left for after PR #326.
- main_python/web/home/style.css: no `transition: all`, 3 fixed colours; not touched because PR #326 edits it.
- Hub Help has its own QC checks (topics, anchors, 4 languages); no feature changed, so no Help edit.

## Done
- 2026-12-13: shared/web/lang th +18, zh +21, ja +21, en +3 (see File status).

## Next
1. QC --changed, push, draft PR; browser check (4 langs, 1280x800 + 390x844, light/dark, console errors) if a browser is allowed.
2. After PR #326 is merged or closed: joined texts in settings.js, shared_pcs.js, busmap.js and a design pass on style.css.
3. Untested here: the Hub on the Windows PC, USB cables, real modules and other PCs on the network.

## Blocked
- nothing (browser question is not blocking the code)
