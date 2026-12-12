# Prasan: 4-language UI (th/en/zh/ja) and reduced-motion CSS

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Conversation: a0f1cf66-3727-4544-ac3d-a5a4ab7eed83
Lease-until: 2026-12-12 20:00 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 19:30 +0700
Branch: gemini/prasan-i18n-motion-1212
Last commit: -
Plan: -

## Goal
Add 4-language UI (th/en/zh/ja) and short responsive CSS transitions with prefers-reduced-motion support to Prasan.

## Doing now
Run MICE changed QC, push branch, open PR with auto-merge, and release lease.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 810fe34e; Prasan baseline 0a127e4

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `handoff/tasks/prasan-i18n-motion-1212.md` | Task handoff | modified | pending QC | uncommitted |
| `docs/changelog/entries/2026-12-12-prasan-i18n-motion.md` | Change log entry | added | pending QC | uncommitted |
| `docs/CHANGELOG.md` | Built change log | modified | pending QC | uncommitted |
| `prasan:core/server.py` | Serve /lang.js and /lang/{en,zh,ja}.json | committed | unit 1/0 | 404fb5a |
| `prasan:web/app.css` | Short transitions and prefers-reduced-motion | committed | unit 1/0 | 404fb5a |
| `prasan:web/index.html` | Load /lang.js | committed | unit 1/0 | 404fb5a |
| `prasan:web/lang.js` | 4-language selector and MutationObserver translator | committed | node --check 0; unit 1/0 | 404fb5a |
| `prasan:web/lang/en.json` | English UI strings | committed | unit 1/0 | 404fb5a |
| `prasan:web/lang/zh.json` | Chinese UI strings | committed | unit 1/0 | 404fb5a |
| `prasan:web/lang/ja.json` | Japanese UI strings | committed | unit 1/0 | 404fb5a |
| `prasan:tests/test_app.py` | Test lang assets and reduced-motion CSS | committed | unit 1/0 | 404fb5a |

## Facts found
- `web/lang.js` skips `.msg` containers so chat messages remain in their original language.

## Done
- Opened https://github.com/Mannaja78520/prasan/pull/11 (`test_lang_assets_and_reduced_motion_css`: 1/0 in 0.586s, `node --check web/lang.js`: exit 0).

## Next
1. Open MICE tracking PR with `auto-merge` and release lease.

## Blocked
- nothing
